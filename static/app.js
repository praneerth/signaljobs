const state0 = window.__INITIAL_STATE__ || {};
const jobsGrid = document.getElementById("jobsGrid");
const searchInput = document.getElementById("searchInput");
const filters = [...document.querySelectorAll(".filter")];
const refreshBtn = document.getElementById("refreshBtn");
const loadMoreBtn = document.getElementById("loadMoreBtn");
const themeBtn = document.getElementById("themeBtn");
const sourceStrip = document.getElementById("sourceStrip");
const overallStatus = document.getElementById("overallStatus");
const jobTotal = document.getElementById("jobTotal");
const warningBox = document.getElementById("warningBox");
const emptyState = document.getElementById("emptyState");

let jobs = state0.jobs || [];
let activeSource = "all";
let visibleCount = 12;

function esc(value = "") {
  return String(value).replace(/[&<>"']/g, ch => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"
  }[ch]));
}

function dateLabel(value) {
  if (!value) return "Date unavailable";
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleDateString(undefined, {
    month:"short", day:"numeric", year:"numeric"
  });
}

function renderSourceStrip(state) {
  const names = ["Remotive","Arbeitnow","Remote OK"];
  const statuses = state.sources || {};
  sourceStrip.innerHTML = names.map(name => {
    const info = statuses[name] || {mode:"unavailable",count:0};
    return `<span class="source-state ${esc(info.mode)}"><i></i>${esc(name)} · ${Number(info.count || 0)}</span>`;
  }).join("");
}

function renderState(state) {
  jobs = state.jobs || [];
  jobTotal.textContent = jobs.length;

  const mode = state.mode || "unknown";
  overallStatus.textContent =
    mode === "live" ? "Live" :
    mode === "mixed" ? "Cache-aware" :
    mode === "sample" ? "Fallback" : "Checking";

  renderSourceStrip(state);

  const problems = Object.entries(state.sources || {})
    .filter(([, info]) => info.mode !== "live")
    .map(([name, info]) => `${name}: ${info.mode}`);

  if (problems.length && mode !== "sample") {
    warningBox.textContent = `Some sources are temporarily degraded (${problems.join(", ")}). Cached records are used when available.`;
    warningBox.classList.remove("hidden");
  } else if (mode === "sample") {
    warningBox.textContent = "Live sources are temporarily unavailable. Clearly labeled fallback data is being shown.";
    warningBox.classList.remove("hidden");
  } else {
    warningBox.classList.add("hidden");
  }

  visibleCount = 12;
  renderJobs();
}

function filteredJobs() {
  const q = searchInput.value.trim().toLowerCase();
  return jobs.filter(job => {
    if (activeSource !== "all" && job.source !== activeSource) return false;
    if (!q) return true;
    const text = [job.title,job.company,job.location,job.category,job.description,job.source]
      .join(" ").toLowerCase();
    return text.includes(q);
  });
}

function renderJobs() {
  const filtered = filteredJobs();
  const visible = filtered.slice(0, visibleCount);

  jobsGrid.innerHTML = visible.map(job => `
    <article class="job-card">
      <div class="job-content">
        <div class="card-top">
          <div>
            <h3>${esc(job.title || "Open role")}</h3>
            <div class="company">${esc(job.company || "Company")}</div>
          </div>
          <span class="source-badge">${esc(job.source || "Source")}</span>
        </div>

        <p class="description">
          ${esc(job.description || "Open the original listing to view the full role details.")}
        </p>

        <div class="meta">
          <span>⌖ ${esc(job.location || "Location unavailable")}</span>
          <span>•</span>
          <span>${esc(job.category || "Jobs")}</span>
          <span>•</span>
          <span>${esc(dateLabel(job.published))}</span>
        </div>

        <a class="open-job" href="${esc(job.url)}" target="_blank" rel="noopener">
          <span>Open on ${esc(job.source || "source")}</span>
          <strong>↗</strong>
        </a>
      </div>
    </article>
  `).join("");

  emptyState.classList.toggle("hidden", filtered.length !== 0);
  loadMoreBtn.classList.toggle("hidden", visibleCount >= filtered.length);
}

async function refreshSources() {
  refreshBtn.classList.add("loading");
  refreshBtn.disabled = true;
  try {
    const res = await fetch("/api/jobs?refresh=1");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const next = await res.json();
    searchInput.value = "";
    activeSource = "all";
    filters.forEach(b => b.classList.toggle("active", b.dataset.source === "all"));
    renderState(next);
  } catch (err) {
    warningBox.textContent = `Refresh request failed: ${err.message}`;
    warningBox.classList.remove("hidden");
  } finally {
    refreshBtn.classList.remove("loading");
    refreshBtn.disabled = false;
  }
}

searchInput.addEventListener("input", () => {
  visibleCount = 12;
  renderJobs();
});

filters.forEach(btn => btn.addEventListener("click", () => {
  activeSource = btn.dataset.source;
  filters.forEach(b => b.classList.toggle("active", b === btn));
  visibleCount = 12;
  renderJobs();
}));

loadMoreBtn.addEventListener("click", () => {
  visibleCount += 12;
  renderJobs();
});

refreshBtn.addEventListener("click", refreshSources);

if (localStorage.getItem("signaljobs-theme") === "dark") {
  document.documentElement.classList.add("dark");
}

themeBtn.addEventListener("click", () => {
  document.documentElement.classList.toggle("dark");
  localStorage.setItem(
    "signaljobs-theme",
    document.documentElement.classList.contains("dark") ? "dark" : "light"
  );
});

renderState(state0);
