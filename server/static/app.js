// pixiv-organiser applet frontend — vanilla JS, no build step.

const state = {
  rules: {},          // category -> [tags]
  focusedCategory: null,
  allTags: [],         // [{tag, count}]
  running: false,
  logCursor: 0,
  pollTimer: null,
};

// ── Tabs ──────────────────────────────────────────────────────────────────

document.querySelectorAll(".tab").forEach(btn => {
  btn.addEventListener("click", () => switchTab(btn.dataset.tab));
});

function switchTab(name) {
  document.querySelectorAll(".tab").forEach(b => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".panel").forEach(p => p.classList.toggle("active", p.id === `tab-${name}`));
  if (name === "status") loadStatus();
  if (name === "rules") loadRules();
}

// ── Status tab ────────────────────────────────────────────────────────────

async function loadStatus() {
  const [env, cache] = await Promise.all([
    fetch("/api/env-status").then(r => r.json()),
    fetch("/api/cache-status").then(r => r.json()),
  ]);

  const envEl = document.getElementById("env-status");
  envEl.innerHTML = "";
  envEl.appendChild(card("PIXIV_REFRESH_TOKEN", env.has_token ? "set" : "missing", env.has_token ? "ok" : "bad"));
  envEl.appendChild(card("PIXIV_USER_ID", env.user_id || "missing", env.has_user_id ? "ok" : "bad"));

  const cacheEl = document.getElementById("cache-status");
  cacheEl.innerHTML = "";
  const labels = {
    bookmarks_raw: "bookmarks_raw.json",
    categorised: "categorised.json",
    checkpoint: "checkpoint.json",
    tag_frequencies: "tag_frequencies.json",
  };
  for (const [key, label] of Object.entries(labels)) {
    const info = cache[key];
    const value = info.exists ? (info.count !== undefined ? `${info.count.toLocaleString()} entries` : "present") : "not generated";
    cacheEl.appendChild(card(label, value, info.exists ? "ok" : "warn"));
  }
}

function card(label, value, tone) {
  const div = document.createElement("div");
  div.className = `card ${tone || ""}`;
  div.innerHTML = `<div class="label">${label}</div><div class="value">${value}</div>`;
  return div;
}

// ── Rules tab ─────────────────────────────────────────────────────────────

async function loadRules() {
  const statusEl = document.getElementById("rules-status");
  statusEl.textContent = "";
  statusEl.className = "status-line";

  const [rulesRes, tagsRes] = await Promise.all([
    fetch("/api/rules").then(r => r.json()),
    fetch("/api/tag-frequencies").then(r => r.json()),
  ]);

  if (rulesRes.error) {
    statusEl.textContent = `Could not load config.py: ${rulesRes.error}`;
    statusEl.className = "status-line bad";
    document.getElementById("category-list").innerHTML = "";
    return;
  }

  state.rules = rulesRes.rules;
  state.allTags = tagsRes.tags || [];
  document.getElementById("tag-count").textContent = `(${state.allTags.length})`;
  renderCategories();
  renderTagList("");
}

function renderCategories() {
  const list = document.getElementById("category-list");
  list.innerHTML = "";
  for (const category of Object.keys(state.rules)) {
    list.appendChild(renderCategoryCard(category));
  }
}

function renderCategoryCard(category) {
  const tags = state.rules[category];
  const card = document.createElement("div");
  card.className = "category-card" + (state.focusedCategory === category ? " focused" : "");
  card.dataset.category = category;

  const head = document.createElement("div");
  head.className = "category-head";

  const nameInput = document.createElement("input");
  nameInput.type = "text";
  nameInput.value = category;
  nameInput.addEventListener("focus", () => setFocusedCategory(category));
  nameInput.addEventListener("change", () => renameCategory(category, nameInput.value.trim()));
  head.appendChild(nameInput);

  const count = document.createElement("span");
  count.className = "tag-count";
  count.textContent = `${tags.length} tag${tags.length === 1 ? "" : "s"}`;
  head.appendChild(count);

  const delBtn = document.createElement("button");
  delBtn.textContent = "Delete";
  delBtn.addEventListener("click", () => deleteCategory(category));
  head.appendChild(delBtn);

  card.appendChild(head);

  const chipList = document.createElement("div");
  chipList.className = "chip-list";
  tags.forEach((tag, idx) => {
    const chip = document.createElement("span");
    chip.className = "chip";
    chip.textContent = tag;
    const rm = document.createElement("button");
    rm.textContent = "×";
    rm.addEventListener("click", () => {
      state.rules[category].splice(idx, 1);
      renderCategories();
    });
    chip.appendChild(rm);
    chipList.appendChild(chip);
  });
  card.appendChild(chipList);

  const addRow = document.createElement("div");
  addRow.className = "add-tag-row";
  const addInput = document.createElement("input");
  addInput.type = "text";
  addInput.placeholder = "Add trigger tag and press Enter…";
  addInput.addEventListener("focus", () => setFocusedCategory(category));
  addInput.addEventListener("keydown", e => {
    if (e.key === "Enter" && addInput.value.trim()) {
      addTagToCategory(category, addInput.value.trim());
      addInput.value = "";
    }
  });
  addRow.appendChild(addInput);
  card.appendChild(addRow);

  card.addEventListener("click", () => setFocusedCategory(category));

  return card;
}

function setFocusedCategory(category) {
  state.focusedCategory = category;
  document.querySelectorAll(".category-card").forEach(c => {
    c.classList.toggle("focused", c.dataset.category === category);
  });
}

function addTagToCategory(category, tag) {
  if (!state.rules[category].includes(tag)) {
    state.rules[category].push(tag);
  }
  renderCategories();
  setFocusedCategory(category);
}

function renameCategory(oldName, newName) {
  if (!newName || newName === oldName) {
    renderCategories();
    return;
  }
  if (state.rules[newName]) {
    alert(`Category "${newName}" already exists.`);
    renderCategories();
    return;
  }
  const entries = Object.entries(state.rules).map(([k, v]) => (k === oldName ? [newName, v] : [k, v]));
  state.rules = Object.fromEntries(entries);
  if (state.focusedCategory === oldName) state.focusedCategory = newName;
  renderCategories();
}

function deleteCategory(category) {
  if (!confirm(`Delete category "${category}"? This only takes effect once you save.`)) return;
  delete state.rules[category];
  renderCategories();
}

document.getElementById("add-category-btn").addEventListener("click", () => {
  let name = "new-category";
  let n = 1;
  while (state.rules[name]) name = `new-category-${n++}`;
  state.rules[name] = [];
  renderCategories();
  setFocusedCategory(name);
});

document.getElementById("save-rules-btn").addEventListener("click", async () => {
  const statusEl = document.getElementById("rules-status");
  const cleaned = Object.fromEntries(
    Object.entries(state.rules).filter(([k]) => k.trim().length > 0)
  );
  const res = await fetch("/api/rules", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rules: cleaned }),
  }).then(r => r.json());

  if (res.error) {
    statusEl.textContent = `Save failed: ${res.error}`;
    statusEl.className = "status-line bad";
  } else {
    statusEl.textContent = "Saved to config.py (previous version backed up to config.py.bak).";
    statusEl.className = "status-line ok";
  }
});

document.getElementById("tag-search").addEventListener("input", e => renderTagList(e.target.value.trim().toLowerCase()));

function renderTagList(filter) {
  const el = document.getElementById("tag-freq-list");
  el.innerHTML = "";
  const items = filter
    ? state.allTags.filter(t => t.tag.toLowerCase().includes(filter))
    : state.allTags.slice(0, 200);

  for (const { tag, count } of items.slice(0, 300)) {
    const row = document.createElement("div");
    row.className = "tag-freq-item";
    row.innerHTML = `<span>${escapeHtml(tag)}</span><span class="count">${count.toLocaleString()}</span>`;
    row.addEventListener("click", () => {
      if (!state.focusedCategory) {
        alert("Click into a category first, then click a tag to add it.");
        return;
      }
      addTagToCategory(state.focusedCategory, tag);
    });
    el.appendChild(row);
  }
}

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// ── Pipeline tab ──────────────────────────────────────────────────────────

document.querySelectorAll(".run-btn").forEach(btn => {
  btn.addEventListener("click", () => runStep(btn.dataset.step));
});

document.getElementById("stop-btn").addEventListener("click", async () => {
  await fetch("/api/run/stop", { method: "POST" });
});

function stepArgs(step) {
  switch (step) {
    case "harvest":
      return { mode: document.getElementById("harvest-mode").value };
    case "analyse":
      return {
        top: Number(document.getElementById("analyse-top").value),
        artist: document.getElementById("analyse-artist").checked,
      };
    case "categorise":
      return { preview: Number(document.getElementById("categorise-preview").value) };
    case "writeback":
      return {
        dry_run: document.getElementById("writeback-dry").checked,
        scan: document.getElementById("writeback-scan").checked,
        reset: document.getElementById("writeback-reset").checked,
        limit: Number(document.getElementById("writeback-limit").value),
      };
    case "verify":
      return { sample: Number(document.getElementById("verify-sample").value) };
  }
}

async function runStep(step) {
  if (state.running) {
    alert("A step is already running — stop it first.");
    return;
  }
  const args = stepArgs(step);
  if (step === "writeback" && !args.dry_run) {
    if (!confirm("This will write tags to your live Pixiv bookmarks. Continue?")) return;
  }

  const res = await fetch(`/api/run/${step}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(args),
  }).then(r => r.json());

  if (res.error) {
    alert(res.error);
    return;
  }

  document.getElementById("console").textContent = "";
  state.logCursor = 0;
  setRunningUI(true, step);
  pollLog();
}

function setRunningUI(running, step) {
  state.running = running;
  document.getElementById("run-indicator").textContent = running ? `running: ${step}` : "idle";
  document.getElementById("stop-btn").disabled = !running;
  document.querySelectorAll(".run-btn").forEach(b => (b.disabled = running));
}

async function pollLog() {
  clearTimeout(state.pollTimer);
  const res = await fetch(`/api/run/log?since=${state.logCursor}`).then(r => r.json());
  if (res.lines.length) {
    const consoleEl = document.getElementById("console");
    consoleEl.textContent += res.lines.join("\n") + "\n";
    consoleEl.scrollTop = consoleEl.scrollHeight;
    state.logCursor = res.next;
  }

  const status = await fetch("/api/run/status").then(r => r.json());
  if (status.running) {
    state.pollTimer = setTimeout(pollLog, 500);
  } else {
    setRunningUI(false, null);
  }
}

// initial load
loadStatus();

// resume polling if a step was already running when the page loaded (e.g. reopened window)
fetch("/api/run/status").then(r => r.json()).then(status => {
  if (status.running) {
    setRunningUI(true, status.step);
    pollLog();
  }
});
