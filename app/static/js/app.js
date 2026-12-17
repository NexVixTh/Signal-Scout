(() => {
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const state = {
    startupId: null,
    startupName: "",
    runId: null,
    pollTimer: null,
    matches: [],
    selectedMatch: null,
    decisionId: null,
    draft: null,
    sourcesSeen: new Map(),
    runStatus: null,
    runError: "",
    eventsSeen: new Set(),
    events: [],
    eventFilter: null,
    lastEventAt: null,
    closeDrawerTimer: null,
    openDrawerFrame: null,
  };

  const pipelineStages = ["queries", "search", "retrieve", "extract", "verify", "matching"];
  const stageLabels = {
    queries: "Queries",
    search: "Search",
    retrieve: "Fetch pages",
    extract: "Ollama extract",
    verify: "Verify quotes",
    matching: "Score fit",
  };
  const criteria = [
    ["industry_subsector", "Industry"],
    ["funding_stage", "Stage"],
    ["geography", "Geography"],
    ["business_model", "Model"],
    ["funding_size", "Cheque"],
  ];

  async function api(path, options = {}) {
    const response = await fetch(path, {
      ...options,
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const message = payload.detail || payload.message || `Request failed (${response.status})`;
      throw new Error(Array.isArray(message) ? message.map((entry) => entry.msg).join(", ") : message);
    }
    return payload;
  }

  function safeHttpUrl(value, base = window.location.href) {
    try {
      const url = new URL(String(value || ""), base);
      return url.protocol === "http:" || url.protocol === "https:" ? url : null;
    } catch {
      return null;
    }
  }

  function showView(name) {
    if (name === "matrix" && !state.runId) return showToast("Start a research run before opening investors.");
    if (name === "studio" && !state.selectedMatch) return showToast("Choose an investor from the matrix first.");
    $$(".view").forEach((view) => view.classList.toggle("active-view", view.id === `view-${name}`));
    $$(".step-link").forEach((button) => button.classList.toggle("active", button.dataset.view === name));
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function showToast(message) {
    const toast = $("#studio-toast");
    toast.textContent = message;
    toast.hidden = false;
    window.clearTimeout(showToast.timer);
    showToast.timer = window.setTimeout(() => { toast.hidden = true; }, 3600);
  }

  function setMetric(element, value, suffix = "") {
    element.replaceChildren(document.createTextNode(String(value)));
    if (suffix) {
      const small = document.createElement("small");
      small.textContent = suffix;
      element.append(small);
    }
  }

  function setRunBadge(status, label = null) {
    const classes = ["idle", "queued", "running", "completed", "failed", "stale"];
    const visibleStatus = status || "idle";
    const text = label || (visibleStatus === "idle" ? "No active run" : visibleStatus.replaceAll("_", " "));
    const researchBadge = $(".view-heading .run-status-pill");
    [researchBadge, $("#top-run-status")].forEach((badge) => {
      badge.classList.remove(...classes);
      badge.classList.add(visibleStatus);
      const labelNode = $("b", badge);
      if (labelNode) labelNode.textContent = text.toUpperCase();
      else badge.textContent = text;
    });
  }

  function updateStartupHeading(name) {
    state.startupName = name || "";
    $("#top-startup-name").textContent = state.startupName || "Select a startup";
  }

  function setFormSection(sectionName) {
    $$(".form-section").forEach((section) => section.classList.toggle("active", section.dataset.formSection === sectionName));
    $$(".form-tab").forEach((tab) => tab.classList.toggle("active", tab.dataset.section === sectionName));
    const sections = $$(".form-section").map((section) => section.dataset.formSection);
    const position = sections.indexOf(sectionName);
    $("#prev-section").hidden = position <= 0;
    $("#next-section").hidden = position === sections.length - 1;
    $("#start-research").hidden = position !== sections.length - 1;
  }

  function validateSection(sectionName) {
    const section = $(`[data-form-section="${sectionName}"]`);
    const invalid = $$("input,textarea,select", section).find((field) => !field.checkValidity());
    if (!invalid) return true;
    invalid.reportValidity();
    invalid.focus();
    return false;
  }

  function updateCompletion() {
    const required = $$("[required]", $("#startup-form"));
    const filled = required.filter((field) => field.value.trim() && field.checkValidity()).length;
    const percent = required.length ? Math.round((filled / required.length) * 100) : 0;
    $("#completion-value").textContent = `${percent}%`;
    $("#completion-bar").style.width = `${percent}%`;
    $$("[data-counter]").forEach((field) => {
      const output = $(".counter b", field.parentElement);
      if (output) output.textContent = `${field.value.length} / ${field.maxLength}`;
    });
  }

  function populateForm(startup) {
    const form = $("#startup-form");
    Object.entries(startup).forEach(([key, value]) => {
      const input = form.elements.namedItem(key);
      if (input) input.value = value || "";
    });
    updateStartupHeading(startup.name);
    $$("#sector-chips button").forEach((chip) => {
      chip.classList.toggle("selected", chip.dataset.sector === startup.subsector);
    });
    updateCompletion();
  }

  async function loadStartups(selectedId = null) {
    const startups = await api("/api/startups");
    const switcher = $("#startup-switcher");
    switcher.replaceChildren(new Option("Select a startup profile", ""));
    startups.forEach((startup) => switcher.add(new Option(startup.name, startup.id)));
    if (selectedId) switcher.value = String(selectedId);
  }

  function addRunHistory(run) {
    const list = $("#run-history");
    $(".rail-empty", list)?.remove();
    const item = document.createElement("button");
    item.type = "button";
    item.className = `run-item${Number(run.run_id) === Number(state.runId) ? " selected" : ""}`;
    item.dataset.runId = run.run_id;
    item.dataset.status = run.status;
    const label = document.createElement("b");
    label.textContent = `Run #${run.run_id}`;
    const status = document.createElement("small");
    const date = run.created_at ? new Date(run.created_at).toLocaleDateString() : "";
    status.textContent = `${date}${date ? " · " : ""}${String(run.status || "").replaceAll("_", " ")}`;
    item.append(label, status);
    item.addEventListener("click", () => loadRun(run.run_id));
    list.prepend(item);
    $("#run-count").textContent = String($$(".run-item", list).length);
  }

  async function loadRunHistory(startupId) {
    const runs = await api(`/api/startups/${startupId}/research-runs`);
    const list = $("#run-history");
    list.replaceChildren();
    runs.slice().reverse().forEach(addRunHistory);
    if (!runs.length) {
      const empty = document.createElement("p");
      empty.className = "rail-empty";
      empty.textContent = "No research runs yet.";
      list.append(empty);
    }
  }

  function clearList(element, emptyText, className) {
    element.replaceChildren();
    if (!emptyText) return;
    const item = document.createElement("li");
    item.className = className;
    item.textContent = emptyText;
    element.append(item);
  }

  function resetPipeline() {
    $$(".pipeline-stage").forEach((stage) => stage.classList.remove("active", "done", "failed", "filtered"));
    $$(".pipeline-link").forEach((link) => link.classList.remove("done"));
  }

  function resetResearchDisplay() {
    state.matches = [];
    state.sourcesSeen.clear();
    state.eventsSeen.clear();
    state.events = [];
    state.lastEventAt = null;
    state.eventFilter = null;
    $("#clear-event-filter").hidden = true;
    $("#event-filter-label").textContent = "All pipeline events";
    clearList($("#query-list"), "Queries appear when a run starts.", "query-empty");
    $("#source-feed").replaceChildren();
    const sourceEmpty = document.createElement("div");
    sourceEmpty.className = "feed-empty";
    sourceEmpty.textContent = "Sources appear as pages are fetched.";
    $("#source-feed").append(sourceEmpty);
    setMetric($("#query-metric"), "0", " / 6");
    setMetric($("#source-metric"), "0");
    setMetric($("#cache-metric"), "0", " / 0");
    setMetric($("#verified-metric"), "0");
    $("#query-progress-label").textContent = "0 / 6";
    $("#source-live-count").textContent = "0";
    $("#view-results").disabled = true;
    $("#research-again").hidden = true;
    $("#research-freshness").textContent = "Status is checked every 2 seconds.";
    $("#research-subtitle").textContent = "Choose a startup profile to inspect a research run.";
    $("#activity-count").textContent = "0 events";
    clearList($("#activity-feed"), "Activity appears when a run starts.", "activity-empty");
    resetPipeline();
    state.runStatus = null;
    state.runError = "";
    setRunBadge("idle");
  }

  function renderQueries(queries, progress, status) {
    const list = $("#query-list");
    list.replaceChildren();
    queries.forEach((query, index) => {
      const item = document.createElement("li");
      const done = index < progress;
      const current = status === "running" && index === progress && progress < queries.length;
      item.className = `query-item${done ? " done" : ""}${current ? " active" : ""}`;
      const number = document.createElement("span");
      number.className = "query-number";
      number.textContent = String(index + 1).padStart(2, "0");
      const stateLabel = document.createElement("span");
      stateLabel.className = "query-state";
      stateLabel.textContent = done ? "Done" : current ? "Running" : "Pending";
      const text = document.createElement("span");
      text.className = "query-text";
      text.textContent = query;
      item.append(number, stateLabel, text);
      list.append(item);
    });
    if (!queries.length) clearList(list, status === "failed" ? "Research failed before queries were generated." : "Queries appear when the run starts.", "query-empty");
    setMetric($("#query-metric"), String(queries.length), " / 6");
    $("#query-progress-label").textContent = `${Math.min(progress, queries.length)} / ${queries.length || 6}`;
  }

  function domainOf(url) {
    return url.hostname.replace(/^www\./i, "");
  }

  function pdfFilename(url, title) {
    const path = decodeURIComponent(url.pathname.split("/").pop() || "");
    if (/\.pdf$/i.test(path)) return path;
    if (/\.pdf$/i.test(title || "")) return title;
    return "";
  }

  function appendSource(source) {
    const url = safeHttpUrl(source.url);
    if (!url || state.sourcesSeen.has(url.href)) return;
    state.sourcesSeen.set(url.href, source);
    const feed = $("#source-feed");
    $(".feed-empty", feed)?.remove();
    const row = document.createElement("article");
    row.className = "source-item";
    const monogram = document.createElement("span");
    monogram.className = "source-monogram";
    monogram.setAttribute("aria-hidden", "true");
    monogram.textContent = domainOf(url).replace(/^www\./i, "").charAt(0).toUpperCase() || "↗";
    const detail = document.createElement("div");
    detail.className = "source-detail";
    const title = document.createElement("h3");
    const filename = pdfFilename(url, source.title);
    title.textContent = filename || source.title || domainOf(url);
    const link = document.createElement("a");
    link.href = url.href;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = filename || domainOf(url);
    detail.append(title, link);
    const badge = document.createElement("span");
    badge.className = `fetch-badge${source.cache_hit ? " cached" : ""}`;
    badge.textContent = source.cache_hit ? "Cached" : "Live";
    row.append(monogram, detail, badge);
    feed.prepend(row);
  }

  function eventPipelineStage(event) {
    const stage = String(event.stage || "").toLowerCase();
    if (stage === "started") return "queries";
    if (stage === "search") return "search";
    if (stage === "retrieve" || stage === "cache") return "retrieve";
    if (stage === "extract") return "extract";
    if (stage === "verify") return "verify";
    if (stage === "matching") return "matching";
    return null;
  }

  function renderPipeline(events, status) {
    resetPipeline();
    const relevant = events.map((event) => ({ event, stage: eventPipelineStage(event) })).filter((item) => item.stage);
    const furthestIndex = relevant.reduce((furthest, item) => Math.max(furthest, pipelineStages.indexOf(item.stage)), -1);
    const failedEvent = [...events].reverse().find((event) => event.severity === "error");
    const failedStage = failedEvent ? eventPipelineStage(failedEvent) : null;
    let activeIndex = furthestIndex;
    if (status === "completed") activeIndex = pipelineStages.length - 1;
    if (status === "failed" && failedStage) activeIndex = pipelineStages.indexOf(failedStage);

    $$(".pipeline-stage").forEach((button) => {
      const index = pipelineStages.indexOf(button.dataset.pipelineStage);
      if (index < 0 || index > activeIndex) return;
      if (status === "failed" && failedStage && button.dataset.pipelineStage === failedStage) button.classList.add("failed");
      else if (status === "running" && index === activeIndex) button.classList.add("active");
      else button.classList.add("done");
    });
    $$(".pipeline-link").forEach((link, index) => {
      if (index < activeIndex && !(status === "failed" && index >= activeIndex)) link.classList.add("done");
    });
    if (state.eventFilter) {
      $(`[data-pipeline-stage="${state.eventFilter}"]`)?.classList.add("filtered");
    }
  }

  function filteredEvents(events) {
    return state.eventFilter
      ? events.filter((event) => eventPipelineStage(event) === state.eventFilter)
      : events;
  }

  function renderActivity(events, force = false) {
    let newEvent = false;
    for (const event of events) {
      if (state.eventsSeen.has(event.id)) continue;
      state.eventsSeen.add(event.id);
      newEvent = true;
    }
    state.events = events;
    if (!newEvent && !force) return;
    const feed = $("#activity-feed");
    feed.replaceChildren();
    const items = filteredEvents(events);
    const groups = new Map();
    items.forEach((event) => {
      const key = [event.stage, event.severity, event.message, event.source_url || ""].join("\u0000");
      const existing = groups.get(key);
      if (existing) {
        existing.count += 1;
        existing.latest = event;
      } else {
        groups.set(key, { first: event, latest: event, count: 1 });
      }
    });
    [...groups.values()].forEach((group) => {
      const event = group.first;
      const item = document.createElement("li");
      item.className = `activity-item ${event.severity || "info"}`;
      const marker = document.createElement("i");
      marker.setAttribute("aria-hidden", "true");
      const body = document.createElement("div");
      const message = document.createElement("p");
      message.textContent = event.message;
      const meta = document.createElement("div");
      meta.className = "activity-meta";
      const stage = document.createElement("span");
      stage.textContent = String(event.stage || "event").toUpperCase();
      const timestamp = document.createElement("time");
      timestamp.dateTime = group.latest.created_at || "";
      timestamp.textContent = new Date(group.latest.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      meta.append(stage, timestamp);
      body.append(message, meta);
      item.append(marker, body);
      const sourceUrl = safeHttpUrl(event.source_url);
      if (sourceUrl) {
        const source = document.createElement("a");
        source.href = sourceUrl.href;
        source.target = "_blank";
        source.rel = "noopener noreferrer";
        source.className = "activity-source";
        source.textContent = domainOf(sourceUrl);
        item.append(source);
      }
      if (group.count > 1) {
        const repeat = document.createElement("span");
        repeat.className = "activity-repeat";
        repeat.textContent = `×${group.count}`;
        repeat.setAttribute("aria-label", `Repeated ${group.count} times`);
        item.append(repeat);
      }
      feed.append(item);
    });
    if (!items.length) {
      const empty = document.createElement("li");
      empty.className = "activity-empty";
      empty.textContent = state.eventFilter ? `No ${stageLabels[state.eventFilter]} events.` : "Activity appears when a run starts.";
      feed.append(empty);
    }
    $("#activity-count").textContent = `${events.length} event${events.length === 1 ? "" : "s"}`;
    if (newEvent && !state.eventFilter) feed.scrollTop = feed.scrollHeight;
  }

  function updateVerifiedMetric(events) {
    const total = events.reduce((sum, event) => {
      const verified = event.message.match(/Evidence check complete:\s*(\d+)\s*claim/i);
      return sum + (verified ? Number(verified[1]) : 0);
    }, 0);
    setMetric($("#verified-metric"), String(total));
  }

  function updateFreshness(events, status) {
    const dates = events.map((event) => new Date(event.created_at).getTime()).filter(Number.isFinite);
    state.lastEventAt = dates.length ? Math.max(...dates) : null;
    const stale = status === "running" && state.lastEventAt !== null && Date.now() - state.lastEventAt >= 120000;
    if (stale) {
      $("#research-freshness").textContent = "No process events received for 2 minutes. The worker may be waiting on a source or local model.";
      setRunBadge("stale", "No recent updates");
      return;
    }
    const latest = state.lastEventAt === null ? null : new Date(state.lastEventAt);
    $("#research-freshness").textContent = latest
      ? `Last process event ${latest.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}. Status refreshes every 2 seconds.`
      : "Waiting for the first process event. Status refreshes every 2 seconds.";
    setRunBadge(status);
  }

  function updateSourceMetrics(sources) {
    sources.forEach(appendSource);
    const visibleSources = [...state.sourcesSeen.values()];
    const cached = visibleSources.filter((source) => source.cache_hit).length;
    const live = visibleSources.length - cached;
    setMetric($("#source-metric"), String(visibleSources.length));
    setMetric($("#cache-metric"), String(cached), ` / ${live}`);
    $("#source-live-count").textContent = String(visibleSources.length);
    if (!visibleSources.length && ["completed", "failed"].includes(state.runStatus)) {
      const empty = document.createElement("div");
      empty.className = "feed-empty";
      empty.textContent = "No source pages were retrieved for this run.";
      $("#source-feed").replaceChildren(empty);
    }
  }

  async function pollRun(runId) {
    if (state.pollTimer) window.clearTimeout(state.pollTimer);
    try {
      const status = await api(`/api/research/${runId}`);
      if (Number(state.runId) !== Number(runId)) return;
      state.startupId = status.startup_id;
      state.runStatus = status.status;
      state.runError = status.error_message || "";
      const events = Array.isArray(status.events) ? status.events : [];
      const queries = Array.isArray(status.queries) ? status.queries : [];
      const sources = Array.isArray(status.sources) ? status.sources : [];

      renderQueries(queries, Number(status.progress_step || 0), status.status);
      renderActivity(events);
      renderPipeline(events, status.status);
      updateVerifiedMetric(events);
      updateSourceMetrics(sources);
      updateFreshness(events, status.status);

      $("#research-subtitle").textContent = status.error_message
        ? `Run finished with an issue: ${status.error_message}`
        : status.status === "completed"
          ? "Research is complete. Review sources and verified claims before deciding."
          : status.status === "failed"
            ? "Research stopped after an error. Review the process console for details."
            : `Current step: ${status.current_step || "Waiting for worker"}`;

      if (status.status === "completed" || status.status === "failed") {
        $("#view-results").disabled = false;
        $("#research-again").hidden = false;
        await loadMatches(runId);
        await loadRunHistory(status.startup_id);
        if (status.status === "failed" && status.error_message) showToast("Research failed. Review the process console for details.");
        return;
      }
      state.pollTimer = window.setTimeout(() => pollRun(runId), 2000);
    } catch (error) {
      if (Number(state.runId) !== Number(runId)) return;
      $("#research-subtitle").textContent = `Unable to refresh research status: ${error.message}`;
      state.pollTimer = window.setTimeout(() => pollRun(runId), 3500);
    }
  }

  async function loadRun(runId) {
    if (state.pollTimer) window.clearTimeout(state.pollTimer);
    state.runId = Number(runId);
    resetResearchDisplay();
    setRunBadge("queued");
    $("#research-state").textContent = "LOADING";
    showView("research");
    await pollRun(state.runId);
  }

  async function loadMatches(runId) {
    state.matches = await api(`/api/research/${runId}/investors`);
    $("#investor-total").textContent = `${state.matches.length} investor${state.matches.length === 1 ? "" : "s"}`;
    const body = $("#investor-table-body");
    body.replaceChildren();
    $("#matrix-empty").hidden = state.matches.length !== 0;
    if (!state.matches.length) {
      const emptyTitle = $("#matrix-empty h3");
      const emptyDescription = $("#matrix-empty p");
      const noSources = state.sourcesSeen.size === 0;
      emptyTitle.textContent = state.runStatus === "failed"
        ? "Research did not finish"
        : noSources ? "No source pages retrieved" : "No verified investor claims";
      emptyDescription.textContent = state.runError
        ? state.runError
        : noSources
          ? "No public sources were retrieved for this run."
          : "Pages were found, but no claims passed exact-quote verification.";
      const row = body.insertRow();
      const cell = row.insertCell();
      cell.colSpan = 7;
      cell.className = "empty-row";
      cell.textContent = state.runError
        ? `Run issue: ${state.runError}`
        : noSources
          ? "Check search configuration and the selected country, then run research again."
          : "No verified claims are available to score.";
      return;
    }
    state.matches.forEach((match, index) => body.append(renderMatch(match, index)));
  }

  function criterionStatus(match, criterion) {
    const assessments = new Set(
      (match.claims || [])
        .filter((claim) => claim.criterion === criterion)
        .map((claim) => claim.assessment),
    );
    if (assessments.size !== 1) return "unknown";
    const assessment = [...assessments][0];
    return assessment === "match" || assessment === "mismatch" ? assessment : "unknown";
  }

  function signatureBar(match) {
    const wrapper = document.createElement("div");
    wrapper.className = "criteria-bars";
    wrapper.setAttribute("aria-label", "Evidence status for five fit criteria");
    criteria.forEach(([key, label]) => {
      const status = criterionStatus(match, key);
      const item = document.createElement("span");
      item.className = `criterion ${status}`;
      item.title = `${label}: ${status}`;
      const bar = document.createElement("i");
      bar.className = "criterion-bar";
      const text = document.createElement("small");
      text.className = "criterion-label";
      text.textContent = label;
      item.append(bar, text);
      wrapper.append(item);
    });
    return wrapper;
  }

  function renderMatch(match, index) {
    const row = document.createElement("tr");
    const rankCell = row.insertCell();
    const rank = document.createElement("span");
    rank.className = "investor-rank";
    rank.textContent = `#${String(index + 1).padStart(2, "0")}`;
    rankCell.append(rank);

    const investorCell = row.insertCell();
    const name = document.createElement("b");
    name.className = "investor-name";
    name.textContent = match.investor_name || "Investor";
    const domainUrl = safeHttpUrl(match.domain?.includes("://") ? match.domain : `https://${match.domain || ""}`);
    if (domainUrl) {
      const domain = document.createElement("a");
      domain.className = "investor-domain";
      domain.href = domainUrl.href;
      domain.target = "_blank";
      domain.rel = "noopener noreferrer";
      domain.textContent = domainOf(domainUrl);
      investorCell.append(name, domain);
    } else investorCell.append(name);

    const fitCell = row.insertCell();
    const status = document.createElement("span");
    const fitStatus = String(match.fit_status || "Situational").toLowerCase();
    status.className = `fit-status ${["strong", "situational", "low"].includes(fitStatus) ? fitStatus : "situational"}`;
    status.textContent = match.fit_status || "Situational";
    fitCell.append(status, progressBar("Fit", match.fit_score, false));

    row.insertCell().append(progressBar("Coverage", match.evidence_coverage, true));
    row.insertCell().append(signatureBar(match));

    const evidenceCell = row.insertCell();
    const evidenceButton = document.createElement("button");
    evidenceButton.className = "text-action evidence-action";
    evidenceButton.type = "button";
    const claimCount = (match.claims || []).length;
    evidenceButton.textContent = `${claimCount} quote${claimCount === 1 ? "" : "s"}`;
    evidenceButton.addEventListener("click", () => openEvidence(match));
    evidenceCell.append(evidenceButton);

    const actionCell = row.insertCell();
    const review = document.createElement("button");
    review.className = "text-action";
    review.type = "button";
    review.textContent = "Review";
    review.addEventListener("click", () => selectForReview(match));
    actionCell.append(review);
    return row;
  }

  function progressBar(label, value, coverage) {
    const block = document.createElement("div");
    const numbers = document.createElement("div");
    numbers.className = "fit-numbers";
    const title = document.createElement("span");
    title.textContent = label;
    const score = document.createElement("b");
    const numericValue = Number(value);
    const scoreValue = Number.isFinite(numericValue) ? Math.min(100, Math.max(0, numericValue)) : 0;
    score.textContent = `${scoreValue.toFixed(1)}%`;
    numbers.append(title, score);
    const track = document.createElement("div");
    track.className = `mini-track${coverage ? " coverage" : ""}`;
    const fill = document.createElement("span");
    fill.style.width = `${scoreValue}%`;
    track.append(fill);
    block.append(numbers, track);
    return block;
  }

  function openEvidence(match) {
    $("#drawer-title").textContent = `${match.investor_name || "Investor"} · Evidence`;
    const container = $("#drawer-claims");
    container.replaceChildren();
    const claims = match.claims || [];
    if (!claims.length) {
      const empty = document.createElement("p");
      empty.className = "no-claims";
      empty.textContent = "No claims passed exact-quote verification for this investor.";
      container.append(empty);
    }
    claims.forEach((claim) => {
      const group = document.createElement("section");
      group.className = "evidence-group";
      const source = document.createElement("div");
      source.className = "evidence-source";
      const sourceUrl = safeHttpUrl(claim.source_url);
      if (sourceUrl) {
        const link = document.createElement("a");
        link.href = sourceUrl.href;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = domainOf(sourceUrl);
        source.append(link);
      } else {
        const invalid = document.createElement("span");
        invalid.className = "evidence-time";
        invalid.textContent = "Source URL unavailable";
        source.append(invalid);
      }
      const timestamp = document.createElement("time");
      timestamp.className = "evidence-time";
      if (claim.retrieved_at) {
        timestamp.dateTime = claim.retrieved_at;
        timestamp.textContent = new Date(claim.retrieved_at).toLocaleString();
      } else timestamp.textContent = "Retrieval time unavailable";
      source.append(timestamp);
      const quote = document.createElement("blockquote");
      quote.className = "evidence-quote";
      quote.textContent = `“${claim.supporting_text || ""}”`;
      const heading = document.createElement("p");
      heading.className = "evidence-criterion";
      const criterion = String(claim.criterion || "Criterion").replaceAll("_", " ");
      heading.textContent = `${criterion} · ${claim.assessment || "unknown"}`;
      group.append(source, quote, heading);
      container.append(group);
    });
    window.clearTimeout(state.closeDrawerTimer);
    window.cancelAnimationFrame(state.openDrawerFrame);
    $("#evidence-overlay").hidden = false;
    const drawer = $("#evidence-drawer");
    drawer.setAttribute("aria-hidden", "false");
    state.openDrawerFrame = requestAnimationFrame(() => {
      if (drawer.getAttribute("aria-hidden") === "false") drawer.classList.add("open");
    });
    $("#close-drawer").focus();
  }

  function closeEvidence() {
    const drawer = $("#evidence-drawer");
    if (drawer.getAttribute("aria-hidden") === "true" && !drawer.classList.contains("open")) return;
    window.cancelAnimationFrame(state.openDrawerFrame);
    drawer.classList.remove("open");
    drawer.setAttribute("aria-hidden", "true");
    window.clearTimeout(state.closeDrawerTimer);
    state.closeDrawerTimer = window.setTimeout(() => { $("#evidence-overlay").hidden = true; }, 240);
  }

  function selectForReview(match) {
    state.selectedMatch = match;
    state.decisionId = match.decision_id;
    state.draft = null;
    $("#studio-investor-name").textContent = match.investor_name || "Investor";
    const fit = Number(match.fit_score);
    const coverage = Number(match.evidence_coverage);
    $("#studio-fit-summary").textContent = `Fit ${Number.isFinite(fit) ? fit.toFixed(1) : "—"}% · Evidence coverage ${Number.isFinite(coverage) ? coverage.toFixed(1) : "—"}%`;
    const fitBadge = $("#studio-fit-badge");
    fitBadge.hidden = false;
    fitBadge.className = `fit-status ${String(match.fit_status || "situational").toLowerCase()}`;
    fitBadge.textContent = match.fit_status || "Situational";
    $("#founder-note").value = "";
    $$(".decision-button").forEach((button) => {
      button.disabled = false;
      button.classList.toggle("selected", button.dataset.decision === match.decision);
    });
    $("#draft-form").hidden = true;
    $("#draft-locked").hidden = false;
    $("#draft-status").textContent = "Approval required";
    $("#draft-status").classList.remove("unlocked");
    $("#draft-save-state").textContent = "SignalScout never sends email.";
    $("#timeline-decision").classList.toggle("done", Boolean(match.decision));
    $("#timeline-decision").querySelector("small").textContent = match.decision
      ? `Recorded: ${match.decision.replaceAll("_", " ")}`
      : "Awaiting decision";
    $("#timeline-outreach").classList.toggle("done", match.decision === "approve");
    $("#timeline-outreach").classList.remove("active");
    showView("studio");
    if (match.decision === "approve" && match.decision_id) loadDraft(match.decision_id);
  }

  async function recordDecision(value) {
    if (!state.selectedMatch) return showToast("Choose an investor from the matrix first.");
    const buttons = $$(".decision-button");
    buttons.forEach((button) => { button.disabled = true; });
    try {
      const result = await api(`/api/matches/${state.selectedMatch.match_id}/decision`, {
        method: "POST",
        body: JSON.stringify({ decision: value, founder_notes: $("#founder-note").value }),
      });
      state.decisionId = result.id;
      state.selectedMatch.decision = value;
      state.selectedMatch.decision_id = result.id;
      buttons.forEach((button) => button.classList.toggle("selected", button.dataset.decision === value));
      $("#timeline-decision").classList.add("done");
      $("#timeline-decision").querySelector("small").textContent = `Recorded: ${value.replaceAll("_", " ")}`;
      await loadMatches(state.runId);
      if (value === "approve") {
        $("#timeline-outreach").classList.add("active");
        await loadDraft(result.id);
        showToast("Approved. Your editable draft is ready; nothing will be sent.");
      } else {
        $("#draft-form").hidden = true;
        $("#draft-locked").hidden = false;
        $("#draft-status").textContent = "Approval required";
        $("#draft-status").classList.remove("unlocked");
        $("#timeline-outreach").classList.remove("done", "active");
        showToast(value === "reject" ? "Decision recorded. No outreach draft was created." : "Research request recorded. No outreach draft was created.");
      }
    } catch (error) {
      showToast(error.message);
    } finally {
      buttons.forEach((button) => { button.disabled = false; });
    }
  }

  async function loadDraft(decisionId) {
    if (!state.selectedMatch || state.selectedMatch.decision !== "approve") {
      showToast("Approve this investor before opening an outreach draft.");
      return;
    }
    try {
      const draft = await api(`/api/decisions/${decisionId}/draft`, { method: "POST" });
      state.draft = draft;
      $("#draft-subject").value = draft.subject;
      $("#draft-body").value = draft.body;
      $("#draft-locked").hidden = true;
      $("#draft-form").hidden = false;
      $("#draft-status").textContent = "Approved · editable";
      $("#draft-status").classList.add("unlocked");
      $("#timeline-outreach").classList.add("done");
    } catch (error) {
      showToast(error.message);
    }
  }

  async function saveDraft(event) {
    event.preventDefault();
    if (!state.decisionId || state.selectedMatch?.decision !== "approve") {
      showToast("Approve this investor before saving an outreach draft.");
      return;
    }
    const data = {
      subject: $("#draft-subject").value,
      body: $("#draft-body").value,
    };
    try {
      const saved = await api(`/api/decisions/${state.decisionId}/draft`, {
        method: "POST",
        body: JSON.stringify(data),
      });
      state.draft = saved;
      $("#draft-save-state").textContent = "Saved to this workspace.";
      showToast("Draft saved.");
    } catch (error) {
      showToast(error.message);
    }
  }

  async function startResearch(startupId) {
    if (!startupId) {
      showToast("Select a saved startup profile before starting research.");
      return;
    }
    if (state.pollTimer) window.clearTimeout(state.pollTimer);
    state.selectedMatch = null;
    state.decisionId = null;
    state.runId = null;
    resetResearchDisplay();
    setRunBadge("queued", "Starting");
    $("#research-state").textContent = "STARTING";
    $("#research-subtitle").textContent = "Creating a research run…";
    showView("research");
    try {
      const run = await api(`/api/research/${startupId}`, { method: "POST" });
      state.runId = run.run_id;
      setRunBadge(run.status || "queued");
      addRunHistory({ run_id: run.run_id, status: run.status, created_at: new Date().toISOString() });
      await pollRun(run.run_id);
    } catch (error) {
      setRunBadge("failed", "Unavailable");
      $("#research-state").textContent = "UNAVAILABLE";
      $("#research-subtitle").textContent = error.message;
      showToast(error.message);
    }
  }

  async function submitStartup(event) {
    event.preventDefault();
    const sections = $$(".form-section").map((section) => section.dataset.formSection);
    for (const section of sections) {
      if (!validateSection(section)) {
        setFormSection(section);
        return;
      }
    }
    const form = new FormData($("#startup-form"));
    const payload = Object.fromEntries(form.entries());
    Object.keys(payload).forEach((key) => { payload[key] = String(payload[key]).trim(); });
    if (!payload.website_url) payload.website_url = null;
    if (!payload.target_raise) payload.target_raise = null;
    $("#start-research").disabled = true;
    $("#form-message").textContent = "Saving profile…";
    try {
      const startup = await api("/api/startups", { method: "POST", body: JSON.stringify(payload) });
      state.startupId = startup.id;
      updateStartupHeading(startup.name);
      await loadStartups(startup.id);
      await loadRunHistory(startup.id);
      $("#form-message").textContent = "Profile saved.";
      await startResearch(startup.id);
    } catch (error) {
      $("#form-message").textContent = error.message;
      showView("profile");
    } finally {
      $("#start-research").disabled = false;
    }
  }

  function resetProfileForm() {
    $("#startup-form").reset();
    $("#startup-form").elements.geography.value = "India";
    $$("#sector-chips button").forEach((button) => button.classList.remove("selected"));
    updateCompletion();
  }

  async function selectStartup(startupId) {
    if (state.pollTimer) window.clearTimeout(state.pollTimer);
    if (!startupId) {
      state.startupId = null;
      state.runId = null;
      state.selectedMatch = null;
      updateStartupHeading("");
      resetProfileForm();
      $("#run-history").replaceChildren();
      const empty = document.createElement("p");
      empty.className = "rail-empty";
      empty.textContent = "No research runs yet.";
      $("#run-history").append(empty);
      $("#run-count").textContent = "0";
      resetResearchDisplay();
      return;
    }
    try {
      const startup = await api(`/api/startups/${startupId}`);
      state.startupId = startup.id;
      state.runId = null;
      state.selectedMatch = null;
      resetResearchDisplay();
      populateForm(startup);
      await loadRunHistory(startup.id);
      showView("profile");
    } catch (error) {
      showToast(error.message);
    }
  }

  function initialize() {
    $$(".step-link").forEach((button) => button.addEventListener("click", () => showView(button.dataset.view)));
    $$(".form-tab").forEach((button) => button.addEventListener("click", () => {
      const current = $(".form-tab.active").dataset.section;
      if (validateSection(current)) setFormSection(button.dataset.section);
    }));
    $("#next-section").addEventListener("click", () => {
      const sections = $$(".form-section").map((section) => section.dataset.formSection);
      const current = $(".form-section.active").dataset.formSection;
      if (validateSection(current)) setFormSection(sections[sections.indexOf(current) + 1]);
    });
    $("#prev-section").addEventListener("click", () => {
      const sections = $$(".form-section").map((section) => section.dataset.formSection);
      const current = $(".form-section.active").dataset.formSection;
      setFormSection(sections[Math.max(0, sections.indexOf(current) - 1)]);
    });
    $("#startup-form").addEventListener("input", updateCompletion);
    $("#startup-form").addEventListener("change", updateCompletion);
    $("#startup-form").addEventListener("submit", submitStartup);
    $("#startup-switcher").addEventListener("change", (event) => selectStartup(event.target.value));
    $("#new-profile-button").addEventListener("click", () => {
      if (state.pollTimer) window.clearTimeout(state.pollTimer);
      state.startupId = null;
      state.runId = null;
      state.selectedMatch = null;
      $("#startup-switcher").value = "";
      updateStartupHeading("");
      resetProfileForm();
      $("#run-history").replaceChildren();
      const empty = document.createElement("p");
      empty.className = "rail-empty";
      empty.textContent = "No research runs yet.";
      $("#run-history").append(empty);
      $("#run-count").textContent = "0";
      resetResearchDisplay();
      setFormSection("basic");
      showView("profile");
    });
    $$("#sector-chips button").forEach((chip) => chip.addEventListener("click", () => {
      $("#startup-form").elements.subsector.value = chip.dataset.sector;
      $$("#sector-chips button").forEach((button) => button.classList.toggle("selected", button === chip));
      updateCompletion();
    }));
    $$(".pipeline-stage").forEach((button) => button.addEventListener("click", () => {
      const stage = button.dataset.pipelineStage;
      state.eventFilter = state.eventFilter === stage ? null : stage;
      $("#event-filter-label").textContent = state.eventFilter ? `${stageLabels[stage]} events` : "All pipeline events";
      $("#clear-event-filter").hidden = !state.eventFilter;
      renderPipeline(state.events, state.runStatus);
      renderActivity(state.events, true);
    }));
    $("#clear-event-filter").addEventListener("click", () => {
      state.eventFilter = null;
      $("#event-filter-label").textContent = "All pipeline events";
      $("#clear-event-filter").hidden = true;
      renderPipeline(state.events, state.runStatus);
      renderActivity(state.events, true);
    });
    $("#view-results").addEventListener("click", () => showView("matrix"));
    $("#research-again").addEventListener("click", () => startResearch(state.startupId));
    $$(".decision-button").forEach((button) => button.addEventListener("click", () => recordDecision(button.dataset.decision)));
    $("#draft-form").addEventListener("submit", saveDraft);
    $("#copy-draft").addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(`Subject: ${$("#draft-subject").value}\n\n${$("#draft-body").value}`);
        showToast("Email copied to clipboard.");
      } catch {
        showToast("Clipboard access was denied by your browser.");
      }
    });
    $("#close-drawer").addEventListener("click", closeEvidence);
    $("#evidence-overlay").addEventListener("click", closeEvidence);
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") closeEvidence();
    });
    loadStartups().then(() => updateCompletion()).catch((error) => showToast(error.message));
    setFormSection("basic");
  }

  document.addEventListener("DOMContentLoaded", initialize);
})();
