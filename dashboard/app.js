"use strict";

const LABEL_ORDER = ["Task", "Run", "Step", "Agent", "Decision", "Evidence"];
const LABEL_X = { Task: 110, Run: 285, Step: 470, Agent: 655, Decision: 845, Evidence: 1005 };
const LABEL_COLORS = {
  Task: "#c084fc",
  Run: "#60a5fa",
  Step: "#2dd4bf",
  Agent: "#fb923c",
  Decision: "#34d399",
  Evidence: "#a3e635",
};
const SVG_NS = "http://www.w3.org/2000/svg";

const state = {
  nodes: [],
  edges: [],
  byId: new Map(),
  positions: new Map(),
  selectedId: null,
  view: { x: 0, y: 0, k: 1 },
};

const graphEl = document.getElementById("graph");
const detailEl = document.getElementById("node-detail");
const checkResultEl = document.getElementById("check-result");
const traceResultEl = document.getElementById("trace-result");
const coverageEl = document.getElementById("coverage-result");
const statusEl = document.getElementById("api-status");

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function clear(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
}

function svgEl(tag, attrs) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    node.setAttribute(key, value);
  }
  return node;
}

function setStatus(mode) {
  statusEl.className = "status-dot" + (mode ? " " + mode : "");
}

async function fetchJson(url) {
  const response = await fetch(url, { cache: "no-store" });
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.error || ("Request failed: " + response.status));
  }
  return payload;
}

function pill(text, kind) {
  return el("span", "pill " + kind, text);
}

function kvRows(pairs) {
  const list = el("dl", "kv");
  for (const [key, value] of pairs) {
    if (value === undefined || value === null || value === "") continue;
    list.append(el("dt", null, key));
    list.append(el("dd", null, value));
  }
  return list;
}

function nodeColor(node) {
  if (node.label === "Decision") {
    if (node.unverified) return "#fbbf24";
    if (node.stale) return "#fb7185";
    return "#34d399";
  }
  return LABEL_COLORS[node.label] || "#94a3b8";
}

function nodeCaption(node) {
  if (node.label === "Decision" || node.label === "Evidence") return node.summary || node.id;
  if (node.label === "Run") return node.run_label || node.started || node.id;
  if (node.label === "Agent") return node.display_name || node.name || node.id;
  return node.name || node.id;
}

function short(text, limit) {
  const value = String(text || "");
  return value.length > limit ? value.slice(0, limit - 1) + "…" : value;
}

function initialPositions(nodes) {
  const byLabel = new Map();
  for (const node of nodes) {
    if (!byLabel.has(node.label)) byLabel.set(node.label, []);
    byLabel.get(node.label).push(node);
  }
  for (const label of LABEL_ORDER) {
    const group = byLabel.get(label) || [];
    group.forEach((node, index) => {
      const y = group.length === 1 ? 310 : 90 + index * ((440 / Math.max(1, group.length - 1)) || 0);
      state.positions.set(node.id, { x: LABEL_X[label], y });
    });
  }
  for (const node of nodes) {
    if (!state.positions.has(node.id)) {
      state.positions.set(node.id, { x: 550, y: 310 });
    }
  }
}

function applyView() {
  const root = graphEl.querySelector("[data-root]");
  if (!root) return;
  root.setAttribute(
    "transform",
    "translate(" + state.view.x + "," + state.view.y + ") scale(" + state.view.k + ")"
  );
}

function renderGraph() {
  clear(graphEl);
  const defs = svgEl("defs");
  const filter = svgEl("filter", { id: "soft-shadow", x: "-60%", y: "-60%", width: "220%", height: "220%" });
  const blur = svgEl("feGaussianBlur", { stdDeviation: "5" });
  filter.appendChild(blur);
  defs.appendChild(filter);
  graphEl.appendChild(defs);

  const root = svgEl("g", { "data-root": "true" });
  graphEl.appendChild(root);

  const edgeLayer = svgEl("g");
  const edgeLabelLayer = svgEl("g");
  const nodeLayer = svgEl("g");
  root.append(edgeLayer, edgeLabelLayer, nodeLayer);

  for (const edge of state.edges) {
    const a = state.positions.get(edge.source);
    const b = state.positions.get(edge.target);
    if (!a || !b) continue;
    const line = svgEl("line", {
      x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: "g-edge",
      "data-edge": edge.source + "->" + edge.target + ":" + edge.type,
    });
    edgeLayer.appendChild(line);

    const label = svgEl("text", {
      x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 - 6,
      class: "g-edge-label", "text-anchor": "middle",
    });
    label.textContent = edge.type;
    label.dataset.edgeLabel = line.dataset.edge;
    edgeLabelLayer.appendChild(label);
  }

  for (const node of state.nodes) {
    const pos = state.positions.get(node.id);
    const color = nodeColor(node);
    const group = svgEl("g", {
      class: "g-node" + (state.selectedId === node.id ? " selected" : ""),
      tabindex: "0",
      role: "button",
      "aria-label": node.id + " " + node.label,
      "data-node-id": node.id,
      transform: "translate(" + pos.x + "," + pos.y + ")",
    });

    const halo = svgEl("circle", { r: 34, fill: color, class: "halo", filter: "url(#soft-shadow)" });
    const ring = svgEl("circle", {
      r: 23, fill: "#07142b", stroke: color, "stroke-width": 3, class: "ring",
    });
    if (node.unverified) ring.setAttribute("stroke-dasharray", "6 5");
    if (node.stale) ring.setAttribute("stroke-width", "4");

    const glyph = svgEl("text", {
      y: 5, "text-anchor": "middle", "font-size": "13",
    });
    glyph.textContent = node.id.replace(/[^a-zA-Z0-9]/g, "").slice(0, 4).toUpperCase() || "•";

    const title = svgEl("text", { y: 42, "text-anchor": "middle", "font-size": "14" });
    title.textContent = short(node.id, 24);

    const sub = svgEl("text", { y: 60, "text-anchor": "middle", "font-size": "11", class: "sub" });
    sub.textContent = short(nodeCaption(node), 30);

    const kind = svgEl("text", { y: -32, "text-anchor": "middle", "font-size": "10", class: "sub" });
    kind.textContent = node.label.toUpperCase();

    group.append(halo, ring, glyph, kind, title, sub);

    group.addEventListener("click", function (event) {
      event.stopPropagation();
      selectNode(node.id, true);
    });
    group.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        selectNode(node.id, true);
      }
    });
    attachDrag(group, node.id);
    nodeLayer.appendChild(group);
  }

  graphEl.querySelectorAll(".g-node").forEach(function (group) {
    group._halo = group.querySelector(".halo");
  });
  applyView();
  bindEdgeHighlight();
}

function bindEdgeHighlight() {
  const groups = graphEl.querySelectorAll(".g-node");
  groups.forEach(function (group) {
    const id = group.dataset.nodeId;
    group.addEventListener("mouseenter", function () { highlightEdges(id, true); });
    group.addEventListener("mouseleave", function () { highlightEdges(id, false); });
  });
}

function highlightEdges(nodeId, on) {
  graphEl.querySelectorAll("[data-edge]").forEach(function (line) {
    const key = line.dataset.edge;
    const active = key.startsWith(nodeId + "->") || key.includes("->" + nodeId + ":");
    line.style.stroke = on && active ? "#22d3ee" : "";
    line.style.strokeWidth = on && active ? "3.2" : "";
  });
  graphEl.querySelectorAll("[data-edge-label]").forEach(function (label) {
    const key = label.dataset.edgeLabel;
    const active = key.startsWith(nodeId + "->") || key.includes("->" + nodeId + ":");
    label.style.fill = on && active ? "#a5f3fc" : "";
  });
}

function attachDrag(group, nodeId) {
  let drag = null;
  group.addEventListener("pointerdown", function (event) {
    const pos = state.positions.get(nodeId);
    drag = {
      startX: event.clientX,
      startY: event.clientY,
      lx: pos.x,
      ly: pos.y,
      moved: false,
    };
    group.setPointerCapture(event.pointerId);
  });
  group.addEventListener("pointermove", function (event) {
    if (!drag) return;
    const dx = (event.clientX - drag.startX) / state.view.k;
    const dy = (event.clientY - drag.startY) / state.view.k;
    if (Math.abs(event.clientX - drag.startX) + Math.abs(event.clientY - drag.startY) > 4) {
      drag.moved = true;
    }
    state.positions.set(nodeId, { x: drag.lx + dx, y: drag.ly + dy });
    group.setAttribute(
      "transform",
      "translate(" + (drag.lx + dx) + "," + (drag.ly + dy) + ")"
    );
  });
  group.addEventListener("pointerup", function () {
    drag = null;
    renderGraph();
  });
}

function attachPanZoom() {
  let pan = null;
  graphEl.addEventListener("pointerdown", function (event) {
    if (event.target !== graphEl) return;
    pan = { x: event.clientX, y: event.clientY, vx: state.view.x, vy: state.view.y };
  });
  graphEl.addEventListener("pointermove", function (event) {
    if (!pan) return;
    state.view.x = pan.vx + (event.clientX - pan.x);
    state.view.y = pan.vy + (event.clientY - pan.y);
    applyView();
  });
  graphEl.addEventListener("pointerup", function () { pan = null; });
  graphEl.addEventListener(
    "wheel",
    function (event) {
      event.preventDefault();
      const factor = event.deltaY < 0 ? 1.08 : 0.92;
      state.view.k = Math.max(0.45, Math.min(2.4, state.view.k * factor));
      applyView();
    },
    { passive: false }
  );
}

function showNodeDetail(node) {
  clear(detailEl);
  const head = el("div");
  head.append(el("strong", null, node.id + " · " + node.label));
  if (node.label === "Decision" && node.stale) head.append(" ", pill("STALE", "bad"));
  if (node.label === "Decision" && node.unverified) head.append(" ", pill("UNVERIFIED", "warn"));
  detailEl.appendChild(head);

  const pairs = [
    ["Summary", node.summary],
    ["Name", node.name],
    ["Status", node.status],
    ["Made", node.made_at],
    ["Recorded", node.recorded_at],
    ["Source", node.source],
    ["Run", node.run_label || node.started],
    ["Display name", node.display_name],
    ["Role", node.role],
    ["Caption", nodeCaption(node)],
    ["Description", node.description],
  ];
  const list = kvRows(pairs);
  if (list.children.length) detailEl.appendChild(list);

  const related = state.edges.filter(function (edge) {
    return edge.source === node.id || edge.target === node.id;
  });
  if (related.length) {
    const relTitle = el("p", null, "Related edges");
    relTitle.style.margin = "12px 0 4px";
    relTitle.style.fontWeight = "800";
    detailEl.appendChild(relTitle);
    for (const edge of related.slice(0, 8)) {
      const line = el("p", "muted", edge.source + " —[" + edge.type + "]→ " + edge.target);
      line.style.margin = "2px 0";
      detailEl.appendChild(line);
    }
  }
}

function selectNode(id, runAction) {
  const node = state.byId.get(id);
  if (!node) return;
  state.selectedId = id;
  renderGraph();
  showNodeDetail(node);
  if (!runAction) return;

  if (node.label === "Decision") {
    document.getElementById("check-input").value = node.id;
    runCheck(node.id);
  } else if (node.label === "Step") {
    document.getElementById("trace-input").value = node.id;
    runTrace(node.id, document.getElementById("at-input").value || null);
  }
}

function renderCheckResult(result) {
  clear(checkResultEl);
  const card = el("div", "state-card");
  let title = "";
  let kind = "";
  if (result.status === "STALE") { title = "STALE"; kind = "stale"; }
  else if (result.status === "CURRENT") { title = "CURRENT"; kind = "current"; }
  else { title = "NOT_FOUND"; kind = "notfound"; }
  card.classList.add(kind);
  card.append(el("div", "state-title", title));

  const pairs = [
    ["Decision", result.decision_id],
    ["Summary", result.summary],
    ["Current", result.current_decision],
    ["Current summary", result.current_summary],
    ["Hops behind", result.hops_behind],
    ["Made", result.decision_made_at],
    ["Current made", result.current_made_at],
  ];
  card.appendChild(kvRows(pairs));

  const affected = result.affected_steps || [];
  if (affected.length) {
    const names = affected.map(function (step) { return step.id; }).join(", ");
    card.append(el("p", null, "Used by: " + names));
  }
  if (result.suggestions && result.suggestions.length) {
    card.append(el("p", "warn", "Did you mean: " + result.suggestions.join(", ") + "?"));
  }
  if (result.action) {
    const label = result.action === "redirect" ? "Action: redirect — act on " + result.current_decision
      : result.action === "proceed" ? "Action: proceed"
      : "Action: stop — do not act on an unknown decision";
    card.append(el("p", "action-line", label));
  }
  checkResultEl.appendChild(card);
}

async function runCheck(decisionId) {
  clear(checkResultEl);
  checkResultEl.append(el("p", "muted", "Checking " + decisionId + "…"));
  try {
    const result = await fetchJson("/api/check?id=" + encodeURIComponent(decisionId));
    renderCheckResult(result);
  } catch (error) {
    clear(checkResultEl);
    checkResultEl.append(el("p", "bad", error.message));
  }
}

function renderTraceResult(payload) {
  clear(traceResultEl);
  const step = payload.step || {};
  const summary = payload.summary || {};
  const head = el("div", "state-card current");
  head.append(el("div", "state-title", "Trace " + (step.id || "")));
  head.appendChild(kvRows([
    ["Step", step.name || step.id],
    ["Run", step.run_id ? step.run_id + " (" + (step.run_started || "") + ")" : ""],
    ["Decisions", summary.decisions],
    ["Stale now", summary.stale_now],
    ["Unverifiable", summary.unverifiable],
    ["As of", summary.at || "today"],
  ]));
  traceResultEl.appendChild(head);

  const rows = payload.decisions || [];
  if (!rows.length) {
    traceResultEl.append(el("p", "muted", "No decisions used by this step."));
  }
  rows.forEach(function (row, index) {
    const item = el("article", "trace-row");
    const heading = el("h3", null, (index + 1) + ". " + row.decision + " — " + (row.what_was_decided || ""));
    item.appendChild(heading);
    const pills = el("div");
    pills.append(row.unverifiable ? pill("UNVERIFIED", "bad") : pill("VERIFIED", "ok"));
    if (row.superseded_by) pills.append(" ", pill("STALE NOW → " + row.superseded_by, "bad"));
    if (row.temporal) {
      const t = row.temporal;
      const text = t.status === "CURRENT_AT_TIME"
        ? "CURRENT AT " + t.at
        : t.status === "STALE_AT_TIME"
          ? "STALE AT " + t.at + " → " + t.current_decision
          : "NOT YET MADE AT " + t.at;
      pills.append(" ", pill(text, t.status === "CURRENT_AT_TIME" ? "ok" : "warn"));
    }
    item.appendChild(pills);
    item.appendChild(kvRows([
      ["Decided by", row.decided_by || "—"],
      ["Origin step", row.origin_step_id ? row.origin_step_id + " (" + (row.origin_step_name || "") + ")" : "—"],
      ["Evidence", row.evidence_id ? row.evidence_id + (row.evidence_summary ? " — " + row.evidence_summary : "") : "none"],
      ["Made", row.decision_made_at],
    ]));
    traceResultEl.appendChild(item);
  });

  const path = payload.path || [];
  if (path.length) {
    const pathTitle = el("h3", null, "Citation path");
    pathTitle.style.marginTop = "6px";
    traceResultEl.appendChild(pathTitle);
    const box = el("div", "trace-row");
    path.slice(0, 14).forEach(function (edge) {
      box.append(el("p", null, edge.source + " —[" + edge.type + "]→ " + edge.target));
    });
    traceResultEl.appendChild(box);
  }

  const report = el("a", "chip report-link", "Download HTML report");
  const at = summary.at || "";
  report.href = "/api/report?step=" + encodeURIComponent(step.id || "") + (at ? "&at=" + encodeURIComponent(at) : "");
  report.setAttribute("download", "ward-trace-" + (step.id || "step") + ".html");
  traceResultEl.appendChild(report);
}

async function runTrace(stepId, at) {
  clear(traceResultEl);
  traceResultEl.append(el("p", "muted", "Tracing " + stepId + "…"));
  try {
    let url = "/api/trace?step=" + encodeURIComponent(stepId);
    if (at) url += "&at=" + encodeURIComponent(at);
    const payload = await fetchJson(url);
    renderTraceResult(payload);
  } catch (error) {
    clear(traceResultEl);
    traceResultEl.append(el("p", "bad", error.message));
  }
}

function renderCoverage(coverage) {
  clear(coverageEl);
  coverageEl.append(el("p", null,
    coverage.decisions + " decisions · " + coverage.stale + " stale · " + coverage.unverified + " unverified"));

  (coverage.stale_decisions || []).forEach(function (row) {
    coverageEl.append(el("p", null,
      "STALE " + row.decision_id + " → " + row.current_decision + " (" + row.hops_behind + " hops)"));
  });
  (coverage.unverified_decisions || []).forEach(function (row) {
    const line = el("p");
    line.append(pill("UNVERIFIED", "warn"), document.createTextNode(" " + row.id + " — " + row.summary));
    coverageEl.appendChild(line);
  });
  if (!coverage.stale && !coverage.unverified) {
    coverageEl.append(el("p", "good", "All decisions are current and verified."));
  }
}

function renderQuickChips(containerId, ids, onPick) {
  const box = document.getElementById(containerId);
  clear(box);
  ids.forEach(function (id) {
    const chip = el("button", "chip", id);
    chip.type = "button";
    chip.addEventListener("click", function () { onPick(id); });
    box.appendChild(chip);
  });
}

function setKpis(graph) {
  const coverage = graph.coverage || {};
  document.getElementById("kpi-decisions").textContent = String(coverage.decisions ?? "–");
  document.getElementById("kpi-stale").textContent = String(coverage.stale ?? "–");
  document.getElementById("kpi-unverified").textContent = String(coverage.unverified ?? "–");
  document.getElementById("kpi-nodes").textContent = String((graph.nodes || []).length);
  document.getElementById("kpi-edges").textContent = String((graph.edges || []).length);
  if (graph.store) {
    document.getElementById("store-pill").textContent = graph.store + " · read-only";
  }
}

async function loadGraph() {
  try {
    const graph = await fetchJson("/api/graph");
    state.nodes = graph.nodes || [];
    state.edges = graph.edges || [];
    state.byId = new Map(state.nodes.map(function (node) { return [node.id, node]; }));
    initialPositions(state.nodes);
    renderGraph();
    setKpis(graph);
    renderCoverage(graph.coverage || {});
    setStatus("ready");

    const decisions = state.nodes.filter(function (n) { return n.label === "Decision"; }).map(function (n) { return n.id; });
    const steps = state.nodes.filter(function (n) { return n.label === "Step"; }).map(function (n) { return n.id; });
    renderQuickChips("check-quick", decisions, function (id) {
      document.getElementById("check-input").value = id;
      runCheck(id);
    });
    renderQuickChips("trace-quick", steps, function (id) {
      document.getElementById("trace-input").value = id;
      runTrace(id, document.getElementById("at-input").value || null);
    });

    const focus = state.byId.get("dec-1") || state.nodes[0];
    if (focus) selectNode(focus.id, false);
    runCheck("dec-1");
    runTrace("step-3", null);
  } catch (error) {
    setStatus("down");
    clear(coverageEl);
    coverageEl.append(el("p", "bad", "Dashboard API unavailable: " + error.message));
    detailEl.textContent = "Could not load the Ward graph. Start the dashboard with: python -m ward dashboard";
  }
}

document.getElementById("check-form").addEventListener("submit", function (event) {
  event.preventDefault();
  const id = document.getElementById("check-input").value.trim();
  if (id) runCheck(id);
});

document.getElementById("trace-form").addEventListener("submit", function (event) {
  event.preventDefault();
  const id = document.getElementById("trace-input").value.trim();
  if (id) runTrace(id, document.getElementById("at-input").value || null);
});

attachPanZoom();
loadGraph();
