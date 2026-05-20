(function () {
  const config = window.ROUTINE_CONFIG;
  const initialTasks = JSON.parse(document.getElementById("initialTasks").textContent);
  let tasks = initialTasks;
  let activeFilter = "all";

  const lists = {
    morning: document.getElementById("list-morning"),
    afternoon: document.getElementById("list-afternoon"),
    evening: document.getElementById("list-evening"),
    night: document.getElementById("list-night"),
  };

  const toastEl = document.getElementById("appToast");
  const toast = new bootstrap.Toast(toastEl, { delay: 2200 });

  function showToast(message) {
    toastEl.querySelector(".toast-body").textContent = message;
    toast.show();
  }

  async function api(url, options = {}) {
    const response = await fetch(url, {
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": config.csrfToken,
      },
      ...options,
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Something went wrong.");
    }
    return data;
  }

  function filteredTasks(category) {
    return tasks.filter((task) => {
      if (task.category !== category) return false;
      if (activeFilter === "completed") return task.completed;
      if (activeFilter === "pending") return !task.completed;
      return true;
    });
  }

  function renderTasks() {
    Object.entries(lists).forEach(([category, list]) => {
      const categoryTasks = filteredTasks(category);
      list.innerHTML = "";
      document.querySelector(`[data-count="${category}"]`).textContent = tasks.filter((task) => task.category === category).length;

      if (!categoryTasks.length) {
        const empty = document.createElement("p");
        empty.className = "empty-state";
        empty.textContent = activeFilter === "all" ? "Nothing planned yet." : "No tasks match this filter.";
        list.appendChild(empty);
        return;
      }

      categoryTasks.forEach((task) => list.appendChild(createTaskElement(task)));
    });
  }

  function createTaskElement(task) {
    const item = document.createElement("div");
    item.className = `task-item${task.completed ? " completed" : ""}`;
    item.dataset.id = task.id;

    const toggle = document.createElement("button");
    toggle.className = "complete-toggle";
    toggle.type = "button";
    toggle.title = task.completed ? "Undo task" : "Complete task";
    toggle.innerHTML = '<i class="bi bi-check-lg"></i>';
    toggle.addEventListener("click", () => toggleTask(task.id));

    const title = document.createElement("div");
    title.className = "task-title";
    title.textContent = task.title;

    const actions = document.createElement("div");
    actions.className = "task-actions";

    const edit = document.createElement("button");
    edit.className = "btn btn-light btn-sm";
    edit.type = "button";
    edit.title = "Edit task";
    edit.innerHTML = '<i class="bi bi-pencil"></i>';
    edit.addEventListener("click", () => editTask(task, title));

    const del = document.createElement("button");
    del.className = "btn btn-light btn-sm";
    del.type = "button";
    del.title = "Delete task";
    del.innerHTML = '<i class="bi bi-trash"></i>';
    del.addEventListener("click", () => deleteTask(task.id));

    actions.append(edit, del);
    item.append(toggle, title, actions);
    return item;
  }

  function updateProgress(progress) {
    if (!progress) return;
    document.getElementById("totalTasks").textContent = progress.total;
    document.getElementById("completedTasks").textContent = progress.completed;
    document.getElementById("pendingTasks").textContent = progress.pending;
    document.getElementById("scoreValue").textContent = progress.score;
    document.getElementById("streakCount").textContent = progress.streak;
    const bar = document.getElementById("progressBar");
    bar.style.width = `${progress.percent}%`;
    bar.textContent = `${progress.percent}%`;
  }

  async function addTask(event) {
    event.preventDefault();
    const titleInput = document.getElementById("taskTitle");
    const categoryInput = document.getElementById("taskCategory");
    const button = document.getElementById("addTaskBtn");
    button.querySelector(".btn-label").classList.add("d-none");
    button.querySelector(".spinner-border").classList.remove("d-none");

    try {
      const data = await api(config.endpoints.tasks, {
        method: "POST",
        body: JSON.stringify({ title: titleInput.value, category: categoryInput.value }),
      });
      tasks.unshift(data.task);
      titleInput.value = "";
      updateProgress(data.progress);
      renderTasks();
      showToast("Task added.");
    } catch (error) {
      showToast(error.message);
    } finally {
      button.querySelector(".btn-label").classList.remove("d-none");
      button.querySelector(".spinner-border").classList.add("d-none");
    }
  }

  async function toggleTask(id) {
    try {
      const data = await api(`/api/tasks/${id}/toggle/`, { method: "POST" });
      tasks = tasks.map((task) => (task.id === id ? data.task : task));
      updateProgress(data.progress);
      renderTasks();
      if (data.task.completed) {
        playCompletionSound();
      }
      showToast(data.task.completed ? "Task completed." : "Task reopened.");
    } catch (error) {
      showToast(error.message);
    }
  }

  async function deleteTask(id) {
    try {
      const data = await api(`/api/tasks/${id}/`, { method: "DELETE" });
      tasks = tasks.filter((task) => task.id !== id);
      updateProgress(data.progress);
      renderTasks();
      showToast("Task deleted.");
    } catch (error) {
      showToast(error.message);
    }
  }

  function editTask(task, titleNode) {
    const input = document.createElement("input");
    input.className = "form-control";
    input.value = task.title;
    titleNode.replaceWith(input);
    input.focus();
    input.select();

    const finish = async () => {
      const title = input.value.trim();
      if (!title || title === task.title) {
        renderTasks();
        return;
      }
      try {
        const data = await api(`/api/tasks/${task.id}/`, {
          method: "PATCH",
          body: JSON.stringify({ title }),
        });
        tasks = tasks.map((item) => (item.id === task.id ? data.task : item));
        updateProgress(data.progress);
        renderTasks();
        showToast("Task updated.");
      } catch (error) {
        showToast(error.message);
        renderTasks();
      }
    };

    input.addEventListener("blur", finish, { once: true });
    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter") input.blur();
      if (event.key === "Escape") renderTasks();
    });
  }

  async function resetDay() {
    if (!confirm("Reset all tasks for today?")) return;
    try {
      const data = await api(config.endpoints.reset, { method: "POST" });
      tasks = [];
      updateProgress(data.progress);
      renderTasks();
      showToast("Day reset.");
    } catch (error) {
      showToast(error.message);
    }
  }

  async function saveRoutine() {
    try {
      const data = await api(config.endpoints.save, { method: "POST" });
      showToast(`${data.saved} tasks saved to your routine.`);
    } catch (error) {
      showToast(error.message);
    }
  }

  async function showSuggestions() {
    const box = document.getElementById("suggestionBox");
    try {
      const data = await api(config.endpoints.suggestions);
      box.innerHTML = "";
      if (!data.suggestions.length) {
        box.classList.remove("d-none");
        box.textContent = "Your routine already has the current suggestions.";
        return;
      }
      data.suggestions.forEach((idea) => {
        const chip = document.createElement("button");
        chip.className = "suggestion-chip";
        chip.type = "button";
        chip.textContent = `+ ${idea.title}`;
        chip.addEventListener("click", async () => {
          const result = await api(config.endpoints.tasks, {
            method: "POST",
            body: JSON.stringify(idea),
          });
          tasks.unshift(result.task);
          updateProgress(result.progress);
          renderTasks();
          chip.remove();
          showToast("Suggestion added.");
        });
        box.appendChild(chip);
      });
      box.classList.remove("d-none");
    } catch (error) {
      showToast(error.message);
    }
  }

  async function nextQuote() {
    const panel = document.querySelector(".quote-panel");
    try {
      const data = await api(config.endpoints.quote);
      document.getElementById("quoteText").textContent = data.quote.text;
      document.getElementById("quoteAuthor").textContent = data.quote.author || "";
      panel.classList.remove("fade-quote");
      void panel.offsetWidth;
      panel.classList.add("fade-quote");
    } catch (error) {
      showToast(error.message);
    }
  }

  function setupFilters() {
    document.querySelectorAll("[data-filter]").forEach((button) => {
      button.addEventListener("click", () => {
        activeFilter = button.dataset.filter;
        document.querySelectorAll("[data-filter]").forEach((btn) => btn.classList.remove("active"));
        button.classList.add("active");
        renderTasks();
      });
    });
  }

  function setupTheme() {
    const saved = localStorage.getItem("routine-theme");
    if (saved === "dark") document.body.classList.add("dark");
    document.getElementById("themeToggle").addEventListener("click", () => {
      document.body.classList.toggle("dark");
      localStorage.setItem("routine-theme", document.body.classList.contains("dark") ? "dark" : "light");
    });
  }

  function playCompletionSound() {
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    if (!AudioContext) return;
    const ctx = new AudioContext();
    const oscillator = ctx.createOscillator();
    const gain = ctx.createGain();
    oscillator.type = "sine";
    oscillator.frequency.value = 660;
    gain.gain.setValueAtTime(0.001, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.08, ctx.currentTime + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.18);
    oscillator.connect(gain);
    gain.connect(ctx.destination);
    oscillator.start();
    oscillator.stop(ctx.currentTime + 0.2);
  }

  function setupTimer() {
    const display = document.getElementById("timerDisplay");
    const mode = document.getElementById("timerMode");
    const ring = document.querySelector(".timer-ring");
    const focusSeconds = 25 * 60;
    const breakSeconds = 5 * 60;
    let total = focusSeconds;
    let remaining = focusSeconds;
    let running = false;
    let interval = null;
    let focusMode = true;

    function paint() {
      const minutes = Math.floor(remaining / 60).toString().padStart(2, "0");
      const seconds = (remaining % 60).toString().padStart(2, "0");
      display.textContent = `${minutes}:${seconds}`;
      mode.textContent = focusMode ? "Focus" : "Break";
      ring.style.setProperty("--progress", `${360 - (remaining / total) * 360}deg`);
    }

    function switchMode() {
      focusMode = !focusMode;
      total = focusMode ? focusSeconds : breakSeconds;
      remaining = total;
      showToast(focusMode ? "Back to focus." : "Break time.");
      paint();
    }

    document.getElementById("timerStart").addEventListener("click", () => {
      if (running) return;
      running = true;
      interval = setInterval(() => {
        remaining -= 1;
        if (remaining <= 0) {
          switchMode();
        }
        paint();
      }, 1000);
    });

    document.getElementById("timerPause").addEventListener("click", () => {
      running = false;
      clearInterval(interval);
    });

    document.getElementById("timerReset").addEventListener("click", () => {
      running = false;
      clearInterval(interval);
      focusMode = true;
      total = focusSeconds;
      remaining = focusSeconds;
      paint();
    });

    paint();
  }

  document.getElementById("taskForm").addEventListener("submit", addTask);
  document.getElementById("resetDay").addEventListener("click", resetDay);
  document.getElementById("saveRoutine").addEventListener("click", saveRoutine);
  document.getElementById("suggestRoutine").addEventListener("click", showSuggestions);
  document.getElementById("downloadRoutine").addEventListener("click", () => window.print());
  document.getElementById("nextQuote").addEventListener("click", nextQuote);
  setupFilters();
  setupTheme();
  setupTimer();
  renderTasks();
})();
