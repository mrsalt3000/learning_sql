(function () {
  "use strict";

  async function api(url, options) {
    const response = await fetch(url, options);
    let body = null;
    try {
      body = await response.json();
    } catch (error) {
      body = { detail: "Сервер вернул не-JSON ответ." };
    }
    if (!response.ok) {
      throw new Error(body && body.detail ? body.detail : "Ошибка запроса");
    }
    return body;
  }

  const glossaryNode = document.getElementById("course-glossary");
  const GLOSSARY = glossaryNode ? JSON.parse(glossaryNode.textContent) : {};
  const termMap = new Map(
    Object.keys(GLOSSARY).map((key) => [key.toLowerCase(), key])
  );
  const termPattern = new RegExp(
    `(?<![\\p{L}\\p{N}_])(${Object.keys(GLOSSARY)
      .sort((a, b) => b.length - a.length)
      .map((key) => key.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))
      .join("|")})(?![\\p{L}\\p{N}_])`,
    "giu"
  );

  function applyGlossary(scope) {
    const roots = scope
      ? [scope]
      : Array.from(document.querySelectorAll(
        ".rich:not([data-glossary]), " +
        ".check-list:not([data-glossary]), " +
        ".theory-hero p:not([data-glossary]), " +
        ".theory-main h2:not([data-glossary]), " +
        ".task-head .lead:not([data-glossary])"
      ));
    if (!roots.length) return;

    for (const root of roots) {
      if (!root || root.dataset.glossary === "1") continue;
      const seen = new Set();
      const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
        acceptNode(node) {
          const parent = node.parentElement;
          if (!parent) return NodeFilter.FILTER_REJECT;
          if (parent.closest("pre, code, a, button, summary, .term, .copy-btn, script, style, textarea")) {
            return NodeFilter.FILTER_REJECT;
          }
          if (!node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
          return NodeFilter.FILTER_ACCEPT;
        },
      });

      const nodes = [];
      while (walker.nextNode()) nodes.push(walker.currentNode);

      for (const node of nodes) {
        const text = node.nodeValue;
        let last = 0;
        let match;
        let fragment = null;
        termPattern.lastIndex = 0;

        while ((match = termPattern.exec(text)) !== null) {
          const key = termMap.get(match[0].toLowerCase());
          if (!key) continue;
          if (!fragment) fragment = document.createDocumentFragment();
          if (match.index > last) {
            fragment.appendChild(document.createTextNode(text.slice(last, match.index)));
          }
          if (seen.has(key)) {
            fragment.appendChild(document.createTextNode(match[0]));
          } else {
            const span = document.createElement("span");
            span.className = "term";
            span.dataset.term = key;
            span.tabIndex = 0;
            span.textContent = match[0];
            fragment.appendChild(span);
            seen.add(key);
          }
          last = match.index + match[0].length;
        }

        if (!fragment) continue;
        fragment.appendChild(document.createTextNode(text.slice(last)));
        node.parentNode.replaceChild(fragment, node);
      }
      root.dataset.glossary = "1";
    }
  }

  const termTip = document.createElement("div");
  termTip.className = "term-tip";
  termTip.setAttribute("role", "tooltip");
  termTip.hidden = true;
  document.body.appendChild(termTip);

  function hideTermTip() {
    termTip.hidden = true;
  }

  function appendTipLine(label, text) {
    const paragraph = document.createElement("p");
    const strong = document.createElement("b");
    strong.textContent = label + ": ";
    paragraph.appendChild(strong);
    paragraph.appendChild(document.createTextNode(text));
    termTip.appendChild(paragraph);
  }

  function showTermTip(term) {
    const entry = GLOSSARY[term.dataset.term];
    if (!entry) return;
    termTip.replaceChildren();
    const title = document.createElement("strong");
    title.textContent = entry.title;
    termTip.appendChild(title);

    const what = document.createElement("p");
    what.textContent = entry.what;
    termTip.appendChild(what);
    appendTipLine("По умолчанию", entry.onByDefault);
    appendTipLine("Когда помогает", entry.when);

    termTip.hidden = false;
    const rect = term.getBoundingClientRect();
    const maxLeft = window.innerWidth - termTip.offsetWidth - 12;
    const left = Math.max(12, Math.min(rect.left, maxLeft));
    let top = rect.top - termTip.offsetHeight - 10;
    if (rect.top < window.innerHeight / 2 || top < 10) {
      top = rect.bottom + 10;
    }
    if (top + termTip.offsetHeight > window.innerHeight - 10) {
      top = Math.max(10, rect.top - termTip.offsetHeight - 10);
    }
    termTip.style.left = `${left}px`;
    termTip.style.top = `${top}px`;
  }

  document.addEventListener("mouseover", (event) => {
    const term = event.target.closest(".term");
    if (term) showTermTip(term);
  });
  document.addEventListener("mouseout", (event) => {
    const term = event.target.closest(".term");
    if (term && !term.contains(event.relatedTarget)) hideTermTip();
  });
  document.addEventListener("focusin", (event) => {
    const term = event.target.closest(".term");
    if (term) showTermTip(term);
  });
  document.addEventListener("focusout", () => hideTermTip());
  document.addEventListener("click", (event) => {
    if (!event.target.closest(".term")) hideTermTip();
  });
  window.addEventListener("scroll", hideTermTip, { passive: true });

  function setSolved(taskId, solved) {
    const badge = document.getElementById("solved-badge");
    const button = document.getElementById("solve-btn");
    if (badge) {
      badge.hidden = !solved;
      badge.classList.toggle("badge-solved", solved);
      badge.classList.toggle("badge-muted", !solved);
    }
    if (button) {
      button.dataset.solved = solved ? "true" : "false";
      button.textContent = solved ? "Снять отметку" : "Отметить решённой";
      button.classList.toggle("btn-primary", !solved);
      button.classList.toggle("btn-ghost", solved);
    }
  }

  async function toggleSolved(button) {
    const taskId = button.dataset.taskId;
    const next = button.dataset.solved !== "true";
    button.disabled = true;
    try {
      const result = await api(`/api/course/tasks/${taskId}/solve`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ solved: next }),
      });
      setSolved(taskId, result.solved);
    } catch (error) {
      alert(error.message);
    } finally {
      button.disabled = false;
    }
  }

  function renderResult(container, result) {
    container.hidden = false;
    container.innerHTML = "";
    container.classList.toggle("ok", Boolean(result.passed));
    container.classList.toggle("fail", !result.passed);

    const title = document.createElement("h4");
    title.textContent = result.passed ? "Задание принято" : "Пока не совпало";
    container.appendChild(title);

    const meta = document.createElement("p");
    meta.className = "hint";
    meta.textContent = `Строк в результате: ${result.row_count}. В эталоне: ${result.expected_row_count}.`;
    container.appendChild(meta);

    if (result.issues && result.issues.length) {
      const list = document.createElement("ul");
      result.issues.forEach((issue) => {
        const item = document.createElement("li");
        item.textContent = issue;
        list.appendChild(item);
      });
      container.appendChild(list);
    }

    if (result.columns && result.columns.length && result.rows && result.rows.length) {
      const wrap = document.createElement("div");
      wrap.className = "result-table";
      const table = document.createElement("table");
      const thead = document.createElement("thead");
      const headRow = document.createElement("tr");
      result.columns.forEach((column) => {
        const th = document.createElement("th");
        th.textContent = column;
        headRow.appendChild(th);
      });
      thead.appendChild(headRow);
      table.appendChild(thead);
      const tbody = document.createElement("tbody");
      result.rows.slice(0, 20).forEach((row) => {
        const tr = document.createElement("tr");
        row.forEach((cell) => {
          const td = document.createElement("td");
          td.textContent = cell === null ? "NULL" : String(cell);
          tr.appendChild(td);
        });
        tbody.appendChild(tr);
      });
      table.appendChild(tbody);
      wrap.appendChild(table);
      container.appendChild(wrap);
    }
  }

  async function checkSql(button) {
    const taskId = button.dataset.taskId;
    const input = document.getElementById("sql-input");
    const container = document.getElementById("check-result");
    if (!input) return;
    const sql = input.value.trim();
    if (!sql) {
      alert("Введите SQL-запрос.");
      return;
    }
    button.disabled = true;
    button.textContent = "Проверяем…";
    try {
      const result = await api(`/api/course/tasks/${taskId}/check`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sql }),
      });
      renderResult(container, result);
      if (result.passed) setSolved(taskId, true);
    } catch (error) {
      container.hidden = false;
      container.classList.remove("ok");
      container.classList.add("fail");
      container.innerHTML = "";
      const title = document.createElement("h4");
      title.textContent = "Ошибка";
      container.appendChild(title);
      const text = document.createElement("p");
      text.textContent = error.message;
      container.appendChild(text);
    } finally {
      button.disabled = false;
      button.textContent = "Проверить";
    }
  }

  async function showSolution(button) {
    const taskId = button.dataset.taskId;
    const box = document.getElementById("solution-box");
    const copy = document.getElementById("copy-solution");
    button.disabled = true;
    try {
      const solution = await api(`/api/course/tasks/${taskId}/solution`);
      box.hidden = false;
      box.innerHTML = "";

      if (solution.sql) {
        const pre = document.createElement("pre");
        const code = document.createElement("code");
        code.textContent = solution.sql;
        pre.appendChild(code);
        box.appendChild(pre);
        if (copy) copy.hidden = false;
      }

      if (solution.note) {
        const note = document.createElement("div");
        note.className = "solution-note rich";
        note.innerHTML = solution.note;
        box.appendChild(note);
        applyGlossary(note);
      }

      if (solution.rubric && solution.rubric.length) {
        const list = document.createElement("ul");
        list.className = "check-list";
        solution.rubric.forEach((item) => {
          const li = document.createElement("li");
          li.textContent = item;
          list.appendChild(li);
        });
        box.appendChild(list);
      }
      button.textContent = "Скрыть решение";
      button.dataset.open = "true";
    } catch (error) {
      alert(error.message);
    } finally {
      button.disabled = false;
    }
  }

  function hideSolution(button) {
    const box = document.getElementById("solution-box");
    const copy = document.getElementById("copy-solution");
    box.hidden = true;
    box.innerHTML = "";
    if (copy) copy.hidden = true;
    button.textContent = "Показать решение";
    button.dataset.open = "false";
  }

  document.addEventListener("click", (event) => {
    const target = event.target.closest("button");
    if (!target) return;

    if (target.id === "solve-btn") {
      toggleSolved(target);
    } else if (target.id === "check-btn") {
      checkSql(target);
    } else if (target.id === "solution-btn") {
      if (target.dataset.open === "true") hideSolution(target);
      else showSolution(target);
    } else if (target.id === "copy-solution") {
      const code = document.querySelector("#solution-box pre code");
      if (code) {
        navigator.clipboard.writeText(code.textContent).then(() => {
          target.textContent = "Скопировано";
          setTimeout(() => { target.textContent = "Копировать SQL"; }, 1400);
        });
      }
    } else if (target.id === "clear-check") {
      const input = document.getElementById("sql-input");
      const result = document.getElementById("check-result");
      if (input) input.value = "";
      if (result) {
        result.hidden = true;
        result.innerHTML = "";
      }
    }
  });

  applyGlossary();

  if (window.location.hash === "#solution") {
    const button = document.getElementById("solution-btn");
    if (button) showSolution(button);
  }
})();
