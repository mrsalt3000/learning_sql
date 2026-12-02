const PROGRESS_KEY = "sqlIndexLab.progress.v1";
const DRAFT_KEY = "sqlIndexLab.drafts.v1";
const SANDBOX_KEY = "sqlIndexLab.sandbox.v1";

const LEVELS = {
  1: "1 · База",
  2: "2 · Средний",
  3: "3 · Продвинутый",
};

const state = {
  tasks: [],
  activeId: null,
  mode: "tasks",
  progress: loadJSON(PROGRESS_KEY, {}),
  drafts: loadJSON(DRAFT_KEY, {}),
  schema: null,
  schemaError: null,
  schemaFilter: "",
  quizChoice: null,
  results: {},
  solutions: {},
  solutionOpen: {},
  solutionLoading: {},
  solutionErrors: {},
  sandboxDraft: (() => {
    try {
      return localStorage.getItem(SANDBOX_KEY) || "SELECT count(*) AS orders FROM orders;";
    } catch {
      return "SELECT count(*) AS orders FROM orders;";
    }
  })(),
  sandboxResult: null,
  sandboxBusy: false,
  dbOk: false,
  busy: false,
};

const $ = (selector) => document.querySelector(selector);

function loadJSON(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function saveJSON(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* private mode */
  }
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[ch]));
}

const nf = new Intl.NumberFormat("ru-RU");

function fmtMs(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) return "—";
  if (number >= 1000) return `${(number / 1000).toFixed(2)} с`;
  if (number >= 10) return `${number.toFixed(1)} мс`;
  return `${number.toFixed(2)} мс`;
}

function activeTask() {
  return state.tasks.find((task) => task.id === state.activeId) || null;
}

function passedCount() {
  return state.tasks.filter((task) => state.progress[task.id]).length;
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  if (!response.ok) {
    const message = data && (data.detail || data.error) ? data.detail || data.error : `HTTP ${response.status}`;
    throw new Error(message);
  }
  return data;
}

/* ---------------- Boot ---------------- */

async function boot() {
  bindUI();
  await loadHealth();
  try {
    const data = await api("/api/tasks");
    state.tasks = data.tasks || [];
  } catch (error) {
    renderFatal(error.message);
    return;
  }
  loadSchema();
  state.activeId = state.tasks.find((task) => !state.progress[task.id])?.id || state.tasks[0]?.id;
  renderAll();
  setInterval(loadHealth, 15000);
}

async function loadHealth() {
  try {
    const data = await api("/api/health");
    state.dbOk = Boolean(data.ok);
    const chip = $("#db-status");
    const text = $("#db-status-text");
    chip.classList.remove("status-loading", "status-ok", "status-bad");
    chip.classList.add(data.ok ? "status-ok" : "status-bad");
    text.textContent = data.ok ? `PostgreSQL · ${data.tables} таблиц` : "PostgreSQL недоступен";
  } catch {
    state.dbOk = false;
    const chip = $("#db-status");
    chip.classList.remove("status-loading", "status-ok");
    chip.classList.add("status-bad");
    $("#db-status-text").textContent = "PostgreSQL недоступен";
  }
}

async function loadSchema() {
  try {
    state.schema = await api("/api/schema");
    state.schemaError = null;
  } catch (error) {
    state.schemaError = error.message;
  }
  renderSchema();
}

function renderFatal(message) {
  $("#workspace").innerHTML = `
    <div class="loading-card">
      <div class="verdict-icon" style="background:var(--danger-dim);color:var(--danger);border:1px solid rgba(255,122,122,.35)">!</div>
      <p>Не удалось загрузить задания</p>
      <span>${esc(message)}</span>
      <button class="btn btn-ghost" onclick="location.reload()">Повторить</button>
    </div>`;
  $("#db-status-text").textContent = "API недоступен";
}

/* ---------------- Rendering ---------------- */

function renderAll() {
  renderTaskList();
  renderWorkspace();
  renderSchema();
  updateModeButton();
}

function renderTaskList() {
  const list = $("#task-list");
  const groups = new Map();
  state.tasks.forEach((task, index) => {
    if (!groups.has(task.level)) groups.set(task.level, []);
    groups.get(task.level).push({ task, index });
  });

  list.innerHTML = [...groups.entries()]
    .sort((a, b) => a[0] - b[0])
    .map(([level, items]) => `
      <div class="task-group">
        <div class="task-group-title">${esc(LEVELS[level] || `Уровень ${level}`)}</div>
        ${items.map(({ task, index }) => {
          const passed = Boolean(state.progress[task.id]);
          const active = state.mode === "tasks" && task.id === state.activeId;
          return `
            <button class="task-item ${passed ? "passed" : ""} ${active ? "active" : ""}"
                    data-task="${esc(task.id)}" type="button"
                    aria-current="${active ? "true" : "false"}">
              <span class="task-num">${String(index + 1).padStart(2, "0")}</span>
              <span class="task-title">${esc(task.title)}</span>
              <span class="task-check" aria-label="${passed ? "Пройдено" : ""}">${passed ? "✓" : ""}</span>
            </button>`;
        }).join("")}
      </div>`)
    .join("");

  list.querySelectorAll(".task-item").forEach((button) => {
    button.addEventListener("click", () => selectTask(button.dataset.task));
  });

  const total = state.tasks.length || 1;
  const done = passedCount();
  $("#progress-count").textContent = `${done} / ${state.tasks.length}`;
  $("#progress-bar").style.width = `${Math.round((done / total) * 100)}%`;
  $("#progress-note").textContent = done === state.tasks.length
    ? "Все задания пройдены. Загляните в ноутбуки, чтобы проверить гипотезы на своих запросах."
    : done === 0
      ? "Начните с первого задания — остальное подскажет план."
      : `Осталось ${state.tasks.length - done}. План запроса покажет, где ещё теряется время.`;
}

function selectTask(taskId) {
  state.mode = "tasks";
  state.activeId = taskId;
  state.quizChoice = null;
  renderTaskList();
  updateModeButton();
  renderWorkspace();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function updateModeButton() {
  const button = $("#sandbox-btn");
  if (!button) return;
  button.textContent = state.mode === "sandbox" ? "К заданиям" : "Свободный режим";
  button.title = state.mode === "sandbox" ? "Вернуться к заданиям" : "Открыть песочницу";
}

function toggleSandbox() {
  state.mode = state.mode === "sandbox" ? "tasks" : "sandbox";
  updateModeButton();
  renderTaskList();
  renderWorkspace();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function renderWorkspace() {
  if (state.mode === "sandbox") {
    renderSandbox();
    return;
  }
  const task = activeTask();
  if (!task) return;
  const index = state.tasks.findIndex((item) => item.id === task.id);
  const draft = state.drafts[task.id] || task.starter || "";
  const previous = state.tasks[index - 1];
  const next = state.tasks[index + 1];
  const levelChip = `<span class="chip chip-level">Уровень ${task.level}</span>`;
  const kindChip = task.kind === "quiz"
    ? `<span class="chip chip-quiz">Квиз</span>`
    : `<span class="chip">Индекс</span>`;
  const tagChips = (task.tags || []).map((tag) => `<span class="chip chip-tag">${esc(tag)}</span>`).join("");

  const referenceBlock = task.reference ? `
    <div class="code-block">
      <div class="code-head"><span>Проверочный запрос · выполняется после вашего индекса</span></div>
      <pre><code>${esc(task.reference)}</code></pre>
    </div>` : "";

  const hintsBlock = `
    <div class="hints">
      ${(task.hints || []).map((hint, hintIndex) => `
        <details class="hint">
          <summary>
            <span class="hint-marker">${hintIndex + 1}</span>
            Подсказка ${hintIndex + 1}
            <span class="chevron">▶</span>
          </summary>
          <div class="hint-body">${esc(hint)}</div>
        </details>`).join("")}
    </div>`;

  const interaction = task.kind === "quiz" ? renderQuizCard(task) : `
    <section class="editor-card" aria-label="Редактор SQL">
      <div class="editor-head">
        <span class="editor-label"><span class="dot"></span>Ваш CREATE INDEX</span>
        <span class="editor-hint"><kbd>Ctrl</kbd> + <kbd>Enter</kbd> — проверить</span>
      </div>
      <textarea id="sql-editor" spellcheck="false" autocomplete="off" autocapitalize="off"
                placeholder="CREATE INDEX ...">${esc(draft)}</textarea>
      <div class="editor-foot">
        <div class="left">
          <button id="check-btn" class="btn btn-primary" type="button" ${state.busy ? "disabled" : ""}>
            ${state.busy ? "Выполняем…" : "Применить и проверить"}
          </button>
          <button id="clear-btn" class="btn btn-ghost" type="button" ${state.busy ? "disabled" : ""}>Очистить</button>
        </div>
        <span class="editor-hint">Индекс создаётся в базе и остаётся до сброса</span>
      </div>
    </section>`;

  $("#workspace").innerHTML = `
    <div class="task-head">
      <div class="task-chips">${levelChip}${kindChip}${tagChips}</div>
      <h2>${esc(task.title)}</h2>
      <div class="goal-box">
        <span class="goal-icon">◎</span>
        <div>
          <div class="label">Цель</div>
          <p>${esc(task.goal)}</p>
        </div>
      </div>
    </div>
    <section class="situation">
      <h3>Ситуация</h3>
      <p>${esc(task.scenario)}</p>
    </section>
    ${referenceBlock}
    <section>
      <h3 class="section-title">Подсказки — открывайте по одной</h3>
      ${hintsBlock}
    </section>
    ${renderSolutionCard(task)}
    ${interaction}
    <div id="result-zone" class="result-zone"></div>
    <nav class="task-nav">
      ${previous ? `<button class="btn btn-ghost" data-nav="${esc(previous.id)}" type="button">← ${esc(previous.title)}</button>` : "<span></span>"}
      ${next ? `<button class="btn btn-ghost" data-nav="${esc(next.id)}" type="button">${esc(next.title)} →</button>` : "<span></span>"}
    </nav>`;

  bindWorkspace(task);
  renderResult(task);
  applySolutionState(task);
}

function renderQuizCard(task) {
  return `
    <section class="quiz-card" aria-label="Вопрос">
      <div class="quiz-question">${esc(task.question)}</div>
      ${(task.options || []).map((option, optionIndex) => `
        <button class="quiz-option" data-option="${optionIndex}" type="button">
          <span class="quiz-radio" aria-hidden="true"></span>
          <span>${esc(option.text)}</span>
        </button>`).join("")}
      <div class="editor-foot" style="border:0;padding:4px 0 0;background:transparent">
        <button id="quiz-submit" class="btn btn-primary" type="button" ${state.busy ? "disabled" : ""}>
          ${state.busy ? "Проверяем…" : "Ответить"}
        </button>
        <span class="editor-hint">Один вариант · объяснение появится после ответа</span>
      </div>
    </section>`;
}

function bindWorkspace(task) {
  const editor = $("#sql-editor");
  if (editor) {
    editor.addEventListener("input", () => {
      state.drafts[task.id] = editor.value;
      saveJSON(DRAFT_KEY, state.drafts);
    });
    editor.addEventListener("keydown", (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
        event.preventDefault();
        runCheck(task);
      }
    });
    $("#check-btn")?.addEventListener("click", () => runCheck(task));
    $("#clear-btn")?.addEventListener("click", () => {
      editor.value = "";
      state.drafts[task.id] = "";
      saveJSON(DRAFT_KEY, state.drafts);
      editor.focus();
    });
  }

  if (task.kind === "quiz") {
    document.querySelectorAll(".quiz-option").forEach((button) => {
      button.addEventListener("click", () => {
        state.quizChoice = Number(button.dataset.option);
        delete state.results[task.id];
        renderQuizSelection();
        renderResult(task);
      });
    });
    $("#quiz-submit")?.addEventListener("click", () => runCheck(task));
    renderQuizSelection();
  }

  $("#solution-btn")?.addEventListener("click", () => {
    state.solutionOpen[task.id] = !state.solutionOpen[task.id];
    applySolutionState(task);
  });

  document.querySelectorAll("[data-nav]").forEach((button) => {
    button.addEventListener("click", () => selectTask(button.dataset.nav));
  });
}

/* ---------------- Answer key ---------------- */

function renderSolutionCard(task) {
  const open = Boolean(state.solutionOpen[task.id]);
  return `
    <section class="solution-card" aria-label="Решебник">
      <div class="solution-head">
        <div>
          <h3>Решебник <span class="spoiler-tag">спойлер</span></h3>
          <p>Готовое решение и разбор — откройте, если застряли или хотите сверить план.</p>
        </div>
        <button id="solution-btn" class="btn btn-ghost" type="button">
          ${open ? "Скрыть решение" : "Показать решение"}
        </button>
      </div>
      <div id="solution-body" class="solution-body" ${open ? "" : "hidden"}></div>
    </section>`;
}

function applySolutionState(task) {
  const body = $("#solution-body");
  const button = $("#solution-btn");
  if (!body || !button) return;
  const open = Boolean(state.solutionOpen[task.id]);
  button.textContent = open ? "Скрыть решение" : "Показать решение";
  if (!open) {
    body.hidden = true;
    body.innerHTML = "";
    return;
  }

  body.hidden = false;
  const data = state.solutions[task.id];
  if (data) {
    body.innerHTML = solutionBodyHtml(data);
    bindSolutionActions(task, data);
    return;
  }

  const error = state.solutionErrors[task.id];
  if (error) {
    body.innerHTML = `
      <div class="solution-error">
        <span>${esc(error)}</span>
        <button id="solution-retry" class="btn btn-ghost" type="button">Повторить</button>
      </div>`;
    $("#solution-retry")?.addEventListener("click", () => {
      delete state.solutionErrors[task.id];
      applySolutionState(task);
    });
    return;
  }

  body.innerHTML = `<div class="solution-loading"><div class="spinner small"></div>Загружаем решение…</div>`;
  if (!state.solutionLoading[task.id]) loadSolution(task);
}

async function loadSolution(task) {
  state.solutionLoading[task.id] = true;
  delete state.solutionErrors[task.id];
  try {
    state.solutions[task.id] = await api(`/api/tasks/${task.id}/solution`);
  } catch (error) {
    state.solutionErrors[task.id] = error.message;
  } finally {
    delete state.solutionLoading[task.id];
    if (state.activeId === task.id && state.solutionOpen[task.id]) {
      applySolutionState(task);
    }
  }
}

function solutionBodyHtml(data) {
  if (data.kind === "quiz") {
    return `
      <div class="solution-answer">
        <span class="solution-label">Правильный ответ</span>
        <p>${esc(data.correct_option)}</p>
      </div>
      <p class="solution-note">${esc(data.note)}</p>`;
  }
  return `
    <div class="code-block solution-code">
      <div class="code-head">
        <span>Готовый индекс</span>
        <button id="copy-solution" class="copy-btn" type="button">Копировать</button>
      </div>
      <pre><code>${esc(data.solution)}</code></pre>
    </div>
    <p class="solution-note">${esc(data.note)}</p>
    <div class="solution-actions">
      <button id="insert-solution" class="btn btn-primary" type="button">Вставить в редактор</button>
    </div>`;
}

function bindSolutionActions(task, data) {
  $("#copy-solution")?.addEventListener("click", () => copyText(data.solution));
  $("#insert-solution")?.addEventListener("click", () => {
    const editor = $("#sql-editor");
    if (!editor) return;
    editor.value = data.solution;
    state.drafts[task.id] = data.solution;
    saveJSON(DRAFT_KEY, state.drafts);
    editor.focus();
    toast("Решение вставлено в редактор");
  });
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    toast("SQL скопирован");
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    try {
      document.execCommand("copy");
      toast("SQL скопирован");
    } catch {
      toast("Не удалось скопировать", true);
    }
    area.remove();
  }
}

function renderQuizSelection() {
  const task = activeTask();
  if (!task || task.kind !== "quiz") return;
  const result = state.results[task.id];
  document.querySelectorAll(".quiz-option").forEach((button) => {
    const optionIndex = Number(button.dataset.option);
    button.classList.toggle("selected", state.quizChoice === optionIndex);
    button.classList.remove("correct", "wrong");
    if (result && result.status !== "error") {
      if (optionIndex === result.correct_index) button.classList.add("correct");
      if (optionIndex === state.quizChoice && result.correct_index !== optionIndex) button.classList.add("wrong");
    }
  });
}

/* ---------------- Sandbox ---------------- */

function renderSandbox() {
  const draft = state.sandboxDraft || "";
  $("#workspace").innerHTML = `
    <div class="task-head">
      <div class="task-chips">
        <span class="chip chip-sandbox">Свободный режим</span>
        <span class="chip">SELECT / WITH</span>
        <span class="chip">CREATE INDEX</span>
      </div>
      <h2>Песочница: запросы и индексы</h2>
      <div class="goal-box">
        <span class="goal-icon">∞</span>
        <div>
          <div class="label">Цель</div>
          <p>Экспериментировать без задания: писать запросы, создавать индексы и сразу смотреть строки, время и план.</p>
        </div>
      </div>
    </div>
    <section class="situation">
      <h3>Правила песочницы</h3>
      <p>Можно выполнять SELECT/WITH и CREATE INDEX. SELECT работает в read-only транзакции, результат ограничен 500 строками; для каждого запроса снимается EXPLAIN (ANALYZE, BUFFERS). Комментарии -- и /* */ разрешены. Созданные индексы удаляются кнопкой «Сбросить индексы».</p>
    </section>
    <section class="editor-card" aria-label="Редактор свободного режима">
      <div class="editor-head">
        <span class="editor-label"><span class="dot"></span>SQL для эксперимента</span>
        <span class="editor-hint"><kbd>Ctrl</kbd> + <kbd>Enter</kbd> — выполнить</span>
      </div>
      <textarea id="sandbox-editor" spellcheck="false" autocomplete="off" autocapitalize="off"
                placeholder="SELECT ... или CREATE INDEX ...">${esc(draft)}</textarea>
      <div class="editor-foot">
        <div class="left">
          <button id="sandbox-run" class="btn btn-primary" type="button" ${state.sandboxBusy ? "disabled" : ""}>
            ${state.sandboxBusy ? "Выполняем…" : "Выполнить"}
          </button>
          <button id="sandbox-clear" class="btn btn-ghost" type="button" ${state.sandboxBusy ? "disabled" : ""}>Очистить</button>
        </div>
        <span class="editor-hint">Комментарии разрешены · результат до 500 строк</span>
      </div>
    </section>
    <div id="sandbox-result" class="result-zone"></div>`;
  bindSandbox();
  renderSandboxResult();
}

function bindSandbox() {
  const editor = $("#sandbox-editor");
  if (!editor) return;
  editor.addEventListener("input", () => {
    state.sandboxDraft = editor.value;
    try {
      localStorage.setItem(SANDBOX_KEY, state.sandboxDraft);
    } catch {
      /* private mode */
    }
  });
  editor.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      runSandbox();
    }
  });
  $("#sandbox-run")?.addEventListener("click", runSandbox);
  $("#sandbox-clear")?.addEventListener("click", () => {
    editor.value = "";
    state.sandboxDraft = "";
    try {
      localStorage.setItem(SANDBOX_KEY, "");
    } catch {
      /* private mode */
    }
    editor.focus();
  });
}

async function runSandbox() {
  if (state.sandboxBusy) return;
  const sql = ($("#sandbox-editor")?.value || "").trim();
  if (!sql) {
    toast("Введите SQL для эксперимента", true);
    return;
  }
  state.sandboxDraft = sql;
  state.sandboxBusy = true;
  const button = $("#sandbox-run");
  if (button) {
    button.disabled = true;
    button.textContent = "Выполняем…";
  }
  try {
    const result = await api("/api/sandbox", {
      method: "POST",
      body: JSON.stringify({ sql }),
    });
    state.sandboxResult = result;
    if (result.kind === "ddl") loadSchema();
  } catch (error) {
    state.sandboxResult = { kind: "error", error: error.message };
    toast(error.message, true);
  } finally {
    state.sandboxBusy = false;
    if (state.mode === "sandbox") renderSandbox();
  }
}

function renderSandboxResult() {
  const zone = $("#sandbox-result");
  if (!zone) return;
  const result = state.sandboxResult;
  if (!result) {
    zone.innerHTML = `
      <div class="sidebar-note" style="max-width:none">
        <h3>Здесь появится результат</h3>
        <p>Выполните SELECT — увидите таблицу, время и дерево плана. Выполните CREATE INDEX — увидите определение и размер индекса. Для сравнения удалите индекс кнопкой «Сбросить индексы».</p>
      </div>`;
    return;
  }

  if (result.kind === "error") {
    zone.innerHTML = `
      <article class="result-card">
        <div class="verdict error">
          <div class="verdict-icon">!</div>
          <div><h3>Ошибка выполнения</h3><p>${esc(result.error || "Неизвестная ошибка")}</p></div>
        </div>
      </article>`;
    return;
  }

  if (result.kind === "ddl") {
    const index = result.index || {};
    zone.innerHTML = `
      <article class="result-card">
        <div class="verdict passed">
          <div class="verdict-icon">✓</div>
          <div><h3>Индекс создан</h3><p>${esc(index.name || result.created_index || "CREATE INDEX выполнен")}</p></div>
        </div>
        <div class="result-body">
          <div class="metrics-grid">
            <div class="metric"><div class="metric-label">Таблица</div><div class="metric-value" style="font-size:13px">${esc(index.table || "—")}</div></div>
            <div class="metric"><div class="metric-label">Метод</div><div class="metric-value" style="font-size:13px">${esc((index.method || "—").toUpperCase())}</div></div>
            <div class="metric"><div class="metric-label">Размер</div><div class="metric-value">${esc(index.size || "—")}</div></div>
          </div>
          <div class="code-block">
            <div class="code-head"><span>Определение индекса</span></div>
            <pre><code>${esc(index.definition || result.created_index || "")}</code></pre>
          </div>
          <div class="sidebar-note" style="max-width:none">
            <h3>Что дальше</h3>
            <p>Выполните SELECT с тем же фильтром и посмотрите план. Если хотите сравнить с исходным планом, удалите индекс кнопкой «Сбросить индексы» и повторите запрос.</p>
          </div>
        </div>
      </article>`;
    return;
  }

  const metrics = result.metrics || {};
  const rows = result.rows || [];
  const columns = result.columns || [];
  const table = columns.length ? `
    <div>
      <h3 class="section-title">Строки результата</h3>
      <div class="result-table-wrap">
        <table class="result-table">
          <thead><tr>${columns.map((column) => `<th>${esc(column)}</th>`).join("")}</tr></thead>
          <tbody>
            ${rows.map((row) => `<tr>${row.map((cell) => `<td>${formatCell(cell)}</td>`).join("")}</tr>`).join("")}
          </tbody>
        </table>
      </div>
      ${result.truncated ? '<p class="table-note">Показаны первые 500 строк — результат обрезан.</p>' : ""}
    </div>` : "";

  zone.innerHTML = `
    <article class="result-card">
      <div class="sandbox-summary">
        <div>
          <h3>Запрос выполнен</h3>
          <p>Вернулось строк: ${nf.format(result.returned_rows || 0)}${result.truncated ? " (обрезано до 500)" : ""}</p>
        </div>
        <span class="chip">SELECT</span>
      </div>
      <div class="result-body">
        <div class="metrics-grid">
          <div class="metric"><div class="metric-label">Execution time</div><div class="metric-value accent">${fmtMs(metrics.execution_ms)}</div><div class="metric-sub">фактическое выполнение</div></div>
          <div class="metric"><div class="metric-label">Planning time</div><div class="metric-value">${fmtMs(metrics.planning_ms)}</div><div class="metric-sub">построение плана</div></div>
          <div class="metric"><div class="metric-label">Строк получено</div><div class="metric-value">${nf.format(result.returned_rows || 0)}</div><div class="metric-sub">${result.truncated ? "лимит 500" : "полный результат"}</div></div>
          <div class="metric"><div class="metric-label">Строк в плане</div><div class="metric-value">${nf.format(metrics.plan_rows || 0)}</div><div class="metric-sub">корневой узел</div></div>
        </div>
        ${table}
        ${renderPlanSection(result)}
        <details class="raw-plan">
          <summary>Сырой EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)</summary>
          <pre>${esc(JSON.stringify(result.raw_plan, null, 2))}</pre>
        </details>
      </div>
    </article>`;
}

function formatCell(value) {
  if (value === null || value === undefined) return '<span class="cell-null">NULL</span>';
  if (typeof value === "object") return esc(JSON.stringify(value));
  return esc(String(value));
}

/* ---------------- Check flow ---------------- */

async function runCheck(task) {
  if (state.busy) return;
  const body = task.kind === "quiz"
    ? { choice: state.quizChoice }
    : { sql: ($("#sql-editor")?.value || "").trim() };

  if (task.kind === "quiz" && body.choice === null) {
    toast("Сначала выберите вариант ответа", true);
    return;
  }
  if (task.kind !== "quiz" && !body.sql) {
    toast("Напишите CREATE INDEX в редакторе", true);
    return;
  }

  state.busy = true;
  renderWorkspace();
  try {
    const result = await api(`/api/tasks/${task.id}/check`, {
      method: "POST",
      body: JSON.stringify(body),
    });
    state.results[task.id] = result;
    if (result.status === "passed") {
      state.progress[task.id] = true;
      saveJSON(PROGRESS_KEY, state.progress);
      toast("Задание принято — индекс работает");
      loadSchema();
    }
  } catch (error) {
    state.results[task.id] = { status: "error", error: error.message };
    toast(error.message, true);
  } finally {
    state.busy = false;
    renderAll();
  }
}

/* ---------------- Result rendering ---------------- */

function renderResult(task) {
  const zone = $("#result-zone");
  if (!zone) return;
  const result = state.results[task.id];
  if (!result) {
    zone.innerHTML = `
      <div class="sidebar-note" style="max-width:none">
        <h3>Что произойдёт после проверки</h3>
        <p>${task.kind === "quiz"
          ? "Вы увидите правильный ответ и разбор того, как планировщик оценивает селективность."
          : "Индекс будет создан в PostgreSQL, затем выполнится проверочный запрос с EXPLAIN (ANALYZE, BUFFERS). Вы увидите реальное время, дерево плана и какие индексы использованы."}</p>
      </div>`;
    return;
  }

  if (result.status === "error") {
    zone.innerHTML = `
      <article class="result-card">
        <div class="verdict error">
          <div class="verdict-icon">!</div>
          <div>
            <h3>Ошибка выполнения</h3>
            <p>${esc(result.error || "Неизвестная ошибка")}</p>
          </div>
        </div>
        <div class="result-body">
          <div class="sidebar-note" style="max-width:none">
            <h3>Что можно проверить</h3>
            <p>Имя индекса должно быть уникальным, выражение — синтаксически корректным, а таблица — существовать в схеме public. Только один CREATE INDEX за проверку.</p>
          </div>
        </div>
      </article>`;
    return;
  }

  if (task.kind === "quiz") {
    const passed = result.status === "passed";
    zone.innerHTML = `
      <article class="result-card">
        <div class="verdict ${passed ? "passed" : "failed"}">
          <div class="verdict-icon">${passed ? "✓" : "→"}</div>
          <div>
            <h3>${passed ? "Верно" : "Пока не сходится"}</h3>
            <p>${passed ? "Ответ совпадает с тем, как планировщик оценивает стоимость." : "Перечитайте подсказки и посмотрите на долю строк в плане."}</p>
          </div>
        </div>
        <div class="result-body">
          <div class="explanation">${esc(result.explanation || "")}</div>
        </div>
      </article>`;
    return;
  }

  const passed = result.status === "passed";
  const checks = (result.checks || []).map((check) => `
    <div class="check-row ${check.ok ? "ok" : "bad"}">
      <span class="check-mark">${check.ok ? "✓" : "✕"}</span>
      <div class="check-text">
        <div class="check-label">${esc(check.label)}</div>
        ${check.detail ? `<div class="check-detail">${esc(check.detail)}</div>` : ""}
      </div>
    </div>`).join("");

  const metrics = result.metrics || {};
  const used = (metrics.indexes_used || []);
  const usedNames = used.map((item) => item.name).join(", ");
  const settings = result.planner_settings || {};
  const settingsNote = Object.keys(settings).length
    ? `<p class="planner-settings">Проверка выполнена с настройками планировщика: ${Object.entries(settings).map(([key, value]) => `${esc(key)} = ${esc(value)}`).join(", ")}</p>`
    : "";
  const metricsBlock = `
    <div class="metrics-grid">
      <div class="metric">
        <div class="metric-label">Execution time</div>
        <div class="metric-value accent">${fmtMs(metrics.execution_ms)}</div>
        <div class="metric-sub">фактическое выполнение</div>
      </div>
      <div class="metric">
        <div class="metric-label">Planning time</div>
        <div class="metric-value">${fmtMs(metrics.planning_ms)}</div>
        <div class="metric-sub">построение плана</div>
      </div>
      <div class="metric">
        <div class="metric-label">Строк в результате</div>
        <div class="metric-value">${nf.format(metrics.rows || 0)}</div>
        <div class="metric-sub">корневой узел плана</div>
      </div>
      <div class="metric">
        <div class="metric-label">Индексы в плане</div>
        <div class="metric-value" style="font-size:12px">${usedNames ? esc(usedNames) : "нет"}</div>
        <div class="metric-sub">${used.length ? used.map((item) => `${item.method.toUpperCase()} · ${item.size}`).join(" · ") : "Seq Scan"}</div>
      </div>
    </div>`;

  zone.innerHTML = `
    <article class="result-card">
      <div class="verdict ${passed ? "passed" : "failed"}">
        <div class="verdict-icon">${passed ? "✓" : "→"}</div>
        <div>
          <h3>${passed ? "Задание принято" : "Пока не сходится"}</h3>
          <p>${passed ? "Все проверки пройдены. Сравните план с тем, что было до индекса." : "Одна или несколько проверок не выполнены — смотрите детали ниже."}</p>
        </div>
      </div>
      <div class="result-body">
        <div>
          <h3 class="section-title">Проверки</h3>
          <div class="check-list">${checks}</div>
        </div>
        ${metricsBlock}
        ${settingsNote}
        ${renderPlanSection(result)}
        <details class="raw-plan">
          <summary>Сырой EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)</summary>
          <pre>${esc(JSON.stringify(result.raw_plan, null, 2))}</pre>
        </details>
      </div>
    </article>`;
}

function planNodeClass(type) {
  if (type.includes("Index")) return "node-index";
  if (type === "Seq Scan") return "node-seq";
  if (type.includes("Join") || type.includes("Loop")) return "node-join";
  if (type.includes("Aggregate") || type.includes("Group")) return "node-agg";
  if (type.includes("Sort")) return "node-sort";
  return "";
}

function planMeta(node) {
  const parts = [];
  if (node["Actual Rows"] !== undefined) parts.push(`rows ${nf.format(node["Actual Rows"])}`);
  if (node["Actual Loops"] !== undefined) parts.push(`loops ${nf.format(node["Actual Loops"])}`);
  if (node["Total Cost"] !== undefined) parts.push(`cost ${node["Startup Cost"]}..${node["Total Cost"]}`);
  ["Index Cond", "Filter", "Hash Cond", "Merge Cond", "Join Filter", "Sort Key", "Group Key", "Rows Removed by Filter", "Heap Fetches"].forEach((key) => {
    if (node[key] !== undefined) {
      const value = Array.isArray(node[key]) ? node[key].join(", ") : node[key];
      parts.push(`${key}: ${value}`);
    }
  });
  return parts.map((part) => `<span>${esc(part)}</span>`).join("");
}

function renderPlanNode(node, depth = 0) {
  const type = node["Node Type"] || "Node";
  const relation = node["Relation Name"] ? `<span class="plan-rel">${esc(node["Relation Name"])}</span>` : "";
  const alias = node["Alias"] && node["Alias"] !== node["Relation Name"] ? `<span class="plan-rel">(${esc(node["Alias"])})</span>` : "";
  const index = node["Index Name"] ? `<span class="plan-index">${esc(node["Index Name"])}</span>` : "";
  const time = node["Actual Total Time"] !== undefined ? fmtMs(node["Actual Total Time"]) : "";
  const children = (node.Plans || []).map((child) => renderPlanNode(child, depth + 1)).join("");
  return `
    <div class="plan-node">
      <div class="plan-row">
        <span class="node-badge ${planNodeClass(type)}">${esc(type)}</span>
        ${relation}${alias}${index}
        <span class="plan-ms">${time}</span>
      </div>
      <div class="plan-meta">${planMeta(node)}</div>
      ${children ? `<div class="plan-children">${children}</div>` : ""}
    </div>`;
}

function renderPlanSection(result) {
  if (!result.plan) return "";
  return `
    <div class="plan-section">
      <div class="plan-toolbar">
        <h3 class="section-title" style="margin:0">План запроса</h3>
        <div class="plan-legend">
          <span class="legend-item"><span class="legend-dot green"></span>Index Scan</span>
          <span class="legend-item"><span class="legend-dot red"></span>Seq Scan</span>
          <span class="legend-item"><span class="legend-dot blue"></span>Join</span>
        </div>
      </div>
      <div class="plan-tree">${renderPlanNode(result.plan)}</div>
    </div>`;
}

/* ---------------- Schema drawer ---------------- */

function renderSchema() {
  const content = $("#schema-content");
  if (!content) return;
  if (state.schemaError) {
    content.innerHTML = `<div class="sidebar-note"><h3>Схема недоступна</h3><p>${esc(state.schemaError)}</p></div>`;
    return;
  }
  if (!state.schema) {
    content.innerHTML = `<div class="sidebar-note"><h3>Загрузка…</h3><p>Читаем каталог PostgreSQL.</p></div>`;
    return;
  }
  const needle = state.schemaFilter.trim().toLowerCase();
  const tables = state.schema.tables
    .map((table) => {
      const columns = table.columns || [];
      const indexes = table.indexes || [];
      const matches = !needle
        || table.name.toLowerCase().includes(needle)
        || columns.some((column) => column.name.toLowerCase().includes(needle));
      if (!matches) return "";
      return `
        <section class="table-card">
          <div class="table-card-head">
            <span class="table-name">${esc(table.name)}</span>
            <span class="table-stats">${nf.format(table.estimated_rows)} строк · ${esc(table.size)}</span>
          </div>
          <div class="table-body">
            <div class="col-list">
              ${columns.map((column) => `
                <div class="col-row">
                  <span class="col-name">${esc(column.name)}</span>
                  <span class="col-type">${esc(column.type)}${column.nullable ? "" : " · not null"}</span>
                </div>`).join("")}
            </div>
            <div class="idx-list">
              ${indexes.length ? indexes.map((index) => `
                <div class="idx-row">
                  <span class="idx-name">${esc(index.name)}</span>
                  <span class="idx-method">${esc(index.method)}</span>
                  ${index.is_partial ? '<span class="idx-partial">partial</span>' : ""}
                  <span class="idx-size">${esc(index.size)}</span>
                </div>`).join("") : '<span class="col-type">индексов нет</span>'}
            </div>
          </div>
        </section>`;
    })
    .join("");
  content.innerHTML = tables || `<div class="sidebar-note"><h3>Ничего не найдено</h3><p>Измените фильтр по таблице или колонке.</p></div>`;
}

/* ---------------- UI wiring ---------------- */

function bindUI() {
  $("#sandbox-btn").addEventListener("click", toggleSandbox);
  $("#schema-btn").addEventListener("click", openSchema);
  $("#schema-close").addEventListener("click", closeSchema);
  $("#schema-overlay").addEventListener("click", closeSchema);
  $("#schema-filter").addEventListener("input", (event) => {
    state.schemaFilter = event.target.value;
    renderSchema();
  });

  $("#reset-btn").addEventListener("click", () => toggleModal(true));
  $("#confirm-cancel").addEventListener("click", () => toggleModal(false));
  $("#modal-overlay").addEventListener("click", () => toggleModal(false));
  $("#confirm-reset").addEventListener("click", resetIndexes);

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      closeSchema();
      toggleModal(false);
    }
  });
}

function openSchema() {
  $("#schema-overlay").hidden = false;
  $("#schema-drawer").hidden = false;
  $("#schema-filter").focus();
  if (!state.schema) loadSchema();
}

function closeSchema() {
  $("#schema-overlay").hidden = true;
  $("#schema-drawer").hidden = true;
}

function toggleModal(open) {
  $("#modal-overlay").hidden = !open;
  $("#confirm-modal").hidden = !open;
  if (open) $("#confirm-cancel").focus();
}

async function resetIndexes() {
  toggleModal(false);
  try {
    const data = await api("/api/reset-indexes", { method: "POST" });
    toast(data.count ? `Удалено индексов: ${data.count}` : "Индексов для удаления не было");
    state.results = {};
    await loadSchema();
    renderWorkspace();
  } catch (error) {
    toast(error.message, true);
  }
}

let toastTimer = null;
function toast(message, isError = false) {
  const element = $("#toast");
  element.textContent = message;
  element.classList.toggle("error", isError);
  element.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    element.hidden = true;
  }, 5200);
}

boot();
