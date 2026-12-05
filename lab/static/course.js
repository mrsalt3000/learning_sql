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

  if (window.location.hash === "#solution") {
    const button = document.getElementById("solution-btn");
    if (button) showSolution(button);
  }
})();
