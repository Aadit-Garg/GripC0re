/* GripGraphics Studio — Form-Driven Deterministic Visual Builder + Dossier Publisher
 * Eliminates raw JSON editing as a prerequisite while keeping `grip_graphics` v1.0 strict validation.
 */

import { api } from "../api.js";
import { can, state } from "../state.js";
import { requireAuthPrompt, toast } from "../components/ui.js";
import { countWords, csvToArr, debounce, downloadSvgMarkup, esc, icon, linesToArr } from "../utils.js";

const TONES = ["neutral", "friction", "bridge", "deep_dive", "opportunity"];
const ADVANTAGES = ["left", "right", "tie", "tradeoff"];

function cloneSpec(obj) {
    return JSON.parse(JSON.stringify(obj));
}

function moveItem(arr, index, delta) {
    const next = index + delta;
    if (next < 0 || next >= arr.length) return;
    const [item] = arr.splice(index, 1);
    arr.splice(next, 0, item);
}

function toneOptions(selected) {
    return TONES.map((t) => `<option value="${t}"${t === selected ? " selected" : ""}>${t.replace("_", " ")}</option>`).join("");
}

function rowActions(arrName, idx, len) {
    return `
        <span class="row-actions">
            <button type="button" class="ghost-link" data-act="up" data-arr="${arrName}" data-idx="${idx}" title="Move up"${idx === 0 ? " disabled" : ""}>↑</button>
            <button type="button" class="ghost-link" data-act="down" data-arr="${arrName}" data-idx="${idx}" title="Move down"${idx >= len - 1 ? " disabled" : ""}>↓</button>
            <button type="button" class="ghost-link" data-act="del" data-arr="${arrName}" data-idx="${idx}" title="Remove" style="color:var(--c-friction);">×</button>
        </span>
    `;
}

function renderTypeSpecificForm(spec) {
    const vt = spec.visual_type;

    if (vt === "flowchart" || vt === "block_diagram") {
        const nodes = spec.nodes || [];
        const edges = spec.edges || [];
        const nodeOpts = (val) => nodes.map((n) => `<option value="${esc(n.id)}"${n.id === val ? " selected" : ""}>${esc(n.label || n.id)}</option>`).join("");
        return `
            <div class="inline-row" style="justify-content:space-between;">
                <span class="aside-label" style="margin:0;">Layout Direction</span>
                <select class="select" data-meta="direction" style="width:auto;min-width:140px;">
                    <option value="LR"${spec.direction !== "TB" ? " selected" : ""}>Left → Right (LR)</option>
                    <option value="TB"${spec.direction === "TB" ? " selected" : ""}>Top → Bottom (TB)</option>
                </select>
            </div>
            <div class="field">
                <div class="inline-row" style="justify-content:space-between;">
                    <label>Nodes (${nodes.length}/12)</label>
                    <button type="button" class="btn-outline" data-add="node" style="height:26px;font-size:11.5px;padding:0 9px;"${nodes.length >= 12 ? " disabled" : ""}>${icon("plus", 12)} Add node</button>
                </div>
                <div class="builder-list">
                    ${nodes.map((n, i) => `
                        <div class="builder-row" data-arr="nodes" data-idx="${i}">
                            <input class="input" data-k="id" value="${esc(n.id)}" placeholder="id" maxlength="48" title="Unique node ID">
                            <input class="input" data-k="label" value="${esc(n.label)}" placeholder="Label" maxlength="64">
                            <input class="input" data-k="sublabel" value="${esc(n.sublabel || "")}" placeholder="Sublabel" maxlength="64">
                            <select class="select" data-k="tone">${toneOptions(n.tone || "neutral")}</select>
                            ${rowActions("nodes", i, nodes.length)}
                        </div>
                    `).join("")}
                </div>
            </div>
            <div class="field">
                <div class="inline-row" style="justify-content:space-between;">
                    <label>Connections (${edges.length}/20)</label>
                    <button type="button" class="btn-outline" data-add="edge" style="height:26px;font-size:11.5px;padding:0 9px;"${nodes.length < 2 || edges.length >= 20 ? " disabled" : ""}>${icon("plus", 12)} Add edge</button>
                </div>
                <div class="builder-list">
                    ${edges.map((e, i) => `
                        <div class="builder-row" data-arr="edges" data-idx="${i}">
                            <select class="select" data-k="from" title="From node">${nodeOpts(e.from)}</select>
                            <select class="select" data-k="to" title="To node">${nodeOpts(e.to)}</select>
                            <input class="input" data-k="label" value="${esc(e.label || "")}" placeholder="Edge label" maxlength="48">
                            <label style="display:inline-flex;align-items:center;gap:4px;font-size:11.5px;text-transform:none;letter-spacing:0;white-space:nowrap;">
                                <input type="checkbox" data-k="dashed"${e.dashed ? " checked" : ""}> Dashed
                            </label>
                            ${rowActions("edges", i, edges.length)}
                        </div>
                    `).join("")}
                </div>
            </div>
        `;
    }

    if (vt === "architecture") {
        const layers = spec.layers || [];
        return `
            <div class="field">
                <div class="inline-row" style="justify-content:space-between;">
                    <label>Architecture Layers (${layers.length}/6)</label>
                    <button type="button" class="btn-outline" data-add="layer" style="height:26px;font-size:11.5px;padding:0 9px;"${layers.length >= 6 ? " disabled" : ""}>${icon("plus", 12)} Add layer</button>
                </div>
                <div class="builder-list">
                    ${layers.map((l, i) => `
                        <div class="builder-row" data-arr="layers" data-idx="${i}">
                            <input class="input" data-k="name" value="${esc(l.name)}" placeholder="Layer name" maxlength="48">
                            <input class="input" data-k="items_csv" value="${esc((l.items || []).join(", "))}" placeholder="Item A, Item B, Item C">
                            <select class="select" data-k="tone">${toneOptions(l.tone || "neutral")}</select>
                            ${rowActions("layers", i, layers.length)}
                        </div>
                    `).join("")}
                </div>
                <span class="mono" style="font-size:10.5px;color:var(--ink-3);">Separate items inside each layer with commas (1–6 items per layer).</span>
            </div>
        `;
    }

    if (vt === "comparison") {
        const cols = spec.columns || ["Approach A", "Approach B"];
        const rows = spec.rows || [];
        return `
            <div class="two-col" style="margin-top:0;">
                <div class="field"><label>Left Column</label><input class="input" data-col="0" value="${esc(cols[0] || "")}" maxlength="48"></div>
                <div class="field"><label>Right Column</label><input class="input" data-col="1" value="${esc(cols[1] || "")}" maxlength="48"></div>
            </div>
            <div class="field">
                <div class="inline-row" style="justify-content:space-between;">
                    <label>Trade-off Rows (${rows.length}/8)</label>
                    <button type="button" class="btn-outline" data-add="row" style="height:26px;font-size:11.5px;padding:0 9px;"${rows.length >= 8 ? " disabled" : ""}>${icon("plus", 12)} Add row</button>
                </div>
                <div class="builder-list">
                    ${rows.map((r, i) => `
                        <div class="builder-row" data-arr="rows" data-idx="${i}">
                            <input class="input" data-k="criterion" value="${esc(r.criterion)}" placeholder="Criterion" maxlength="40">
                            <input class="input" data-k="left" value="${esc(r.left)}" placeholder="Left value" maxlength="72">
                            <input class="input" data-k="right" value="${esc(r.right)}" placeholder="Right value" maxlength="72">
                            <select class="select" data-k="advantage" title="Advantage">${ADVANTAGES.map((a) => `<option value="${a}"${a === (r.advantage || "tradeoff") ? " selected" : ""}>${a}</option>`).join("")}</select>
                            ${rowActions("rows", i, rows.length)}
                        </div>
                    `).join("")}
                </div>
            </div>
        `;
    }

    if (vt === "timeline") {
        const events = spec.events || [];
        return `
            <div class="field">
                <div class="inline-row" style="justify-content:space-between;">
                    <label>Milestones (${events.length}/8)</label>
                    <button type="button" class="btn-outline" data-add="event" style="height:26px;font-size:11.5px;padding:0 9px;"${events.length >= 8 ? " disabled" : ""}>${icon("plus", 12)} Add milestone</button>
                </div>
                <div class="builder-list">
                    ${events.map((ev, i) => `
                        <div class="builder-row" data-arr="events" data-idx="${i}">
                            <input class="input" data-k="marker" value="${esc(ev.marker)}" placeholder="Phase / Year" maxlength="24">
                            <input class="input" data-k="title" value="${esc(ev.title)}" placeholder="Title" maxlength="48">
                            <input class="input" data-k="detail" value="${esc(ev.detail || "")}" placeholder="Detail" maxlength="80">
                            <select class="select" data-k="tone">${toneOptions(ev.tone || "neutral")}</select>
                            ${rowActions("events", i, events.length)}
                        </div>
                    `).join("")}
                </div>
            </div>
        `;
    }

    if (vt === "sequence") {
        const actors = spec.actors || [];
        const messages = spec.messages || [];
        const actorOpts = (val) => actors.map((a) => `<option value="${esc(a)}"${a === val ? " selected" : ""}>${esc(a)}</option>`).join("");
        return `
            <div class="field">
                <label>Actors (comma-separated, 2–6)</label>
                <input class="input" data-meta="actors_csv" value="${esc(actors.join(", "))}" placeholder="Host PC, Probe, Target MCU">
            </div>
            <div class="field">
                <div class="inline-row" style="justify-content:space-between;">
                    <label>Messages (${messages.length}/12)</label>
                    <button type="button" class="btn-outline" data-add="message" style="height:26px;font-size:11.5px;padding:0 9px;"${actors.length < 2 || messages.length >= 12 ? " disabled" : ""}>${icon("plus", 12)} Add message</button>
                </div>
                <div class="builder-list">
                    ${messages.map((m, i) => `
                        <div class="builder-row" data-arr="messages" data-idx="${i}">
                            <select class="select" data-k="from" title="From actor">${actorOpts(m.from)}</select>
                            <select class="select" data-k="to" title="To actor">${actorOpts(m.to)}</select>
                            <input class="input" data-k="label" value="${esc(m.label)}" placeholder="Message label" maxlength="64">
                            <select class="select" data-k="tone">${toneOptions(m.tone || "neutral")}</select>
                            <label style="display:inline-flex;align-items:center;gap:4px;font-size:11.5px;text-transform:none;letter-spacing:0;white-space:nowrap;">
                                <input type="checkbox" data-k="dashed"${m.dashed ? " checked" : ""}> Dashed
                            </label>
                            ${rowActions("messages", i, messages.length)}
                        </div>
                    `).join("")}
                </div>
            </div>
        `;
    }

    if (vt === "bar_chart") {
        const bars = spec.bars || [];
        return `
            <div class="two-col" style="margin-top:0;">
                <div class="field"><label>Unit suffix</label><input class="input" data-meta="unit" value="${esc(spec.unit || "")}" placeholder="ms, %, KB" maxlength="24"></div>
                <div class="field"><label>Source attribution note</label><input class="input" data-meta="source_note" value="${esc(spec.source_note || "")}" placeholder="Bench source / citation" maxlength="180"></div>
            </div>
            <div class="field">
                <div class="inline-row" style="justify-content:space-between;">
                    <label>Bars (${bars.length}/10)</label>
                    <button type="button" class="btn-outline" data-add="bar" style="height:26px;font-size:11.5px;padding:0 9px;"${bars.length >= 10 ? " disabled" : ""}>${icon("plus", 12)} Add bar</button>
                </div>
                <div class="builder-list">
                    ${bars.map((b, i) => `
                        <div class="builder-row" data-arr="bars" data-idx="${i}">
                            <input class="input" data-k="label" value="${esc(b.label)}" placeholder="Label" maxlength="32">
                            <input class="input" type="number" step="any" min="0" data-k="value" value="${esc(b.value)}" placeholder="Value">
                            <input class="input" data-k="annotation" value="${esc(b.annotation || "")}" placeholder="Note" maxlength="32">
                            <select class="select" data-k="tone">${toneOptions(b.tone || "neutral")}</select>
                            ${rowActions("bars", i, bars.length)}
                        </div>
                    `).join("")}
                </div>
            </div>
        `;
    }

    return `<p class="prose" style="font-size:13px;">Unsupported visual type: ${esc(vt)}</p>`;
}

export async function mountGraphicsStudio(container) {
    container.innerHTML = `<div class="skeleton-grid"><div class="skeleton-card"></div><div class="skeleton-card"></div></div>`;
    let tplData;
    try {
        tplData = await api("/api/graphics/templates");
    } catch (err) {
        container.innerHTML = `<div class="alert-bar">${esc(err.message)}</div>`;
        return;
    }

    const templates = tplData.templates || [];
    const limits = tplData.word_limits || { target_min: 400, target_max: 700, hard_max: 800, summary_max: 80 };
    let selectedTplId = templates[0]?.id || "engineering_process";
    let currentSpec = cloneSpec(templates[0]?.spec || {});
    let lastValidSvg = "";
    let lastError = "";
    let rawJsonOpen = false;
    let previewTheme = state.previewTheme || "paper";
    let mode = state.studioMode === "dossier" ? "dossier" : "diagram";

    function syncRawTextarea() {
        const ta = container.querySelector("#raw-spec-json");
        if (ta && document.activeElement !== ta) {
            ta.value = JSON.stringify(currentSpec, null, 2);
        }
    }

    async function runPreview() {
        const canvas = container.querySelector("#gfx-preview-canvas");
        const errEl = container.querySelector("#gfx-validation-err");
        const dlBtn = container.querySelector("#gfx-dl-btn");
        const pill = container.querySelector("#schema-status-pill");
        if (!canvas) return;
        try {
            const res = await api("/api/graphics/preview", {
                method: "POST",
                body: JSON.stringify({ spec: currentSpec }),
            });
            lastValidSvg = res.svg;
            lastError = "";
            canvas.setAttribute("data-preview-theme", previewTheme);
            canvas.innerHTML = res.svg;
            if (errEl) { errEl.hidden = true; errEl.textContent = ""; }
            if (pill) { pill.className = "status-pill ok"; pill.textContent = "Diagram looks good"; }
            if (dlBtn) dlBtn.disabled = false;
        } catch (err) {
            lastError = err.message;
            if (errEl) { errEl.hidden = false; errEl.textContent = `Heads up: ${err.message}`; }
            if (pill) { pill.className = "status-pill warn"; pill.textContent = "Needs a quick tweak"; }
            if (dlBtn) dlBtn.disabled = !lastValidSvg;
        }
    }

    const debouncedPreview = debounce(runPreview, 180);

    function renderFormOnly() {
        const formHost = container.querySelector("#builder-fields");
        if (!formHost) return;
        formHost.innerHTML = `
            <div class="two-col" style="margin-top:0;">
                <div class="field"><label>Diagram Title</label><input class="input" data-meta="title" value="${esc(currentSpec.title || "")}" maxlength="120"></div>
                <div class="field">
                    <label>Diagram Type</label>
                    <select class="select" data-meta="visual_type">
                        ${["flowchart", "block_diagram", "architecture", "comparison", "timeline", "sequence", "bar_chart"].map((vt) =>
                            `<option value="${vt}"${currentSpec.visual_type === vt ? " selected" : ""}>${vt.replace("_", " ")}</option>`
                        ).join("")}
                    </select>
                </div>
            </div>
            <div class="field"><label>Caption / Description</label><input class="input" data-meta="description" value="${esc(currentSpec.description || "")}" maxlength="320"></div>
            ${renderTypeSpecificForm(currentSpec)}
        `;
        bindFormEvents();
        syncRawTextarea();
    }

    function bindFormEvents() {
        const formHost = container.querySelector("#builder-fields");
        if (!formHost) return;

        formHost.querySelectorAll("[data-meta]").forEach((el) => {
            el.addEventListener("input", () => {
                const key = el.getAttribute("data-meta");
                if (key === "visual_type") {
                    const nextType = el.value;
                    if ((nextType === "flowchart" || nextType === "block_diagram") && (currentSpec.visual_type === "flowchart" || currentSpec.visual_type === "block_diagram")) {
                        currentSpec.visual_type = nextType;
                    } else {
                        const match = templates.find((t) => t.visual_type === nextType) || templates[0];
                        currentSpec = cloneSpec(match.spec);
                        currentSpec.visual_type = nextType;
                        selectedTplId = match.id;
                        const tplSel = container.querySelector("#studio-template-select");
                        if (tplSel) tplSel.value = match.id;
                    }
                    renderFormOnly();
                    debouncedPreview();
                    return;
                }
                if (key === "actors_csv") {
                    const nextActors = csvToArr(el.value).slice(0, 6);
                    currentSpec.actors = nextActors;
                    if (nextActors.length >= 2) {
                        currentSpec.messages = (currentSpec.messages || []).map((m) => ({
                            ...m,
                            from: nextActors.includes(m.from) ? m.from : nextActors[0],
                            to: nextActors.includes(m.to) ? m.to : nextActors[1],
                        }));
                    }
                    syncRawTextarea();
                    debouncedPreview();
                    return;
                }
                currentSpec[key] = el.value;
                syncRawTextarea();
                debouncedPreview();
            });
            if (el.tagName === "SELECT" && el.getAttribute("data-meta") === "actors_csv") return;
            if (el.getAttribute("data-meta") === "actors_csv") {
                el.addEventListener("change", () => renderFormOnly());
            }
        });

        formHost.querySelectorAll("[data-col]").forEach((el) => {
            el.addEventListener("input", () => {
                const idx = Number(el.getAttribute("data-col"));
                if (!Array.isArray(currentSpec.columns)) currentSpec.columns = ["Approach A", "Approach B"];
                currentSpec.columns[idx] = el.value;
                syncRawTextarea();
                debouncedPreview();
            });
        });

        formHost.querySelectorAll(".builder-row [data-k]").forEach((el) => {
            const eventName = el.type === "checkbox" || el.tagName === "SELECT" ? "change" : "input";
            el.addEventListener(eventName, () => {
                const row = el.closest(".builder-row");
                const arrName = row.getAttribute("data-arr");
                const idx = Number(row.getAttribute("data-idx"));
                const key = el.getAttribute("data-k");
                const target = (currentSpec[arrName] || [])[idx];
                if (!target) return;
                if (key === "items_csv") {
                    target.items = csvToArr(el.value).slice(0, 6);
                } else if (key === "value") {
                    target.value = Math.max(0, Number(el.value || 0));
                } else if (el.type === "checkbox") {
                    target[key] = el.checked;
                } else if (key === "id" && arrName === "nodes") {
                    const oldId = target.id;
                    target.id = el.value;
                    (currentSpec.edges || []).forEach((edge) => {
                        if (edge.from === oldId) edge.from = el.value;
                        if (edge.to === oldId) edge.to = el.value;
                    });
                } else {
                    target[key] = el.value;
                }
                syncRawTextarea();
                debouncedPreview();
            });
        });

        formHost.querySelectorAll("[data-act]").forEach((btn) => {
            btn.addEventListener("click", () => {
                const act = btn.getAttribute("data-act");
                const arrName = btn.getAttribute("data-arr");
                const idx = Number(btn.getAttribute("data-idx"));
                const arr = currentSpec[arrName];
                if (!Array.isArray(arr)) return;
                if (act === "up") moveItem(arr, idx, -1);
                if (act === "down") moveItem(arr, idx, 1);
                if (act === "del") {
                    const removed = arr[idx];
                    arr.splice(idx, 1);
                    if (arrName === "nodes" && removed) {
                        currentSpec.edges = (currentSpec.edges || []).filter((e) => e.from !== removed.id && e.to !== removed.id);
                    }
                }
                renderFormOnly();
                debouncedPreview();
            });
        });

        formHost.querySelectorAll("[data-add]").forEach((btn) => {
            btn.addEventListener("click", () => {
                const kind = btn.getAttribute("data-add");
                if (kind === "node") {
                    const id = `n${(currentSpec.nodes || []).length + 1}_${Math.floor(Math.random() * 90 + 10)}`;
                    currentSpec.nodes = [...(currentSpec.nodes || []), { id, label: "New Stage", sublabel: "", tone: "neutral" }];
                } else if (kind === "edge" && (currentSpec.nodes || []).length >= 2) {
                    currentSpec.edges = [...(currentSpec.edges || []), { from: currentSpec.nodes[0].id, to: currentSpec.nodes[1].id, label: "", dashed: false }];
                } else if (kind === "layer") {
                    currentSpec.layers = [...(currentSpec.layers || []), { name: "New Layer", tone: "neutral", items: ["Component A", "Component B"] }];
                } else if (kind === "row") {
                    currentSpec.rows = [...(currentSpec.rows || []), { criterion: "Criterion", left: "Option A", right: "Option B", advantage: "tradeoff" }];
                } else if (kind === "event") {
                    currentSpec.events = [...(currentSpec.events || []), { marker: `Phase ${(currentSpec.events || []).length + 1}`, title: "Milestone", detail: "Key detail", tone: "neutral" }];
                } else if (kind === "message" && (currentSpec.actors || []).length >= 2) {
                    currentSpec.messages = [...(currentSpec.messages || []), { from: currentSpec.actors[0], to: currentSpec.actors[1], label: "signal", dashed: false, tone: "neutral" }];
                } else if (kind === "bar") {
                    currentSpec.bars = [...(currentSpec.bars || []), { label: "Item", value: 50, tone: "bridge", annotation: "" }];
                }
                renderFormOnly();
                debouncedPreview();
            });
        });
    }

    function renderStudioShell() {
        container.innerHTML = `
            <div class="inline-row" style="justify-content:space-between;margin-bottom:16px;">
                <div class="mode-switch" role="group" aria-label="Studio mode">
                    <button type="button" class="${mode === "diagram" ? "active" : ""}" data-studio-mode="diagram">${icon("diagram", 13)} Standalone diagram</button>
                    <button type="button" class="${mode === "dossier" ? "active" : ""}" data-studio-mode="dossier">${icon("book", 13)} Write a briefing</button>
                </div>
                <span class="status-pill ok" id="schema-status-pill">Diagram looks good</span>
            </div>

            <div class="studio-grid">
                <div class="studio-left">
                    <div class="inline-row" style="justify-content:space-between;">
                        <h3 class="clean-card-title" style="margin:0;">${icon("diagram", 15)} Sketch with simple fields</h3>
                        <span style="font-size:11.5px;color:var(--ink-muted);">No JSON needed</span>
                    </div>
                    <div class="field">
                        <label>Template Preset</label>
                        <select id="studio-template-select" class="select">
                            ${templates.map((t) => `<option value="${esc(t.id)}"${t.id === selectedTplId ? " selected" : ""}>${esc(t.name)} — ${esc(t.description)}</option>`).join("")}
                        </select>
                    </div>
                    <div id="builder-fields" style="display:flex;flex-direction:column;gap:14px;"></div>

                    <details id="raw-json-details"${rawJsonOpen ? " open" : ""} style="border-top:1px solid var(--border-hairline);padding-top:12px;">
                        <summary class="mono" style="cursor:pointer;font-size:11.5px;color:var(--ink-secondary);user-select:none;">Advanced: Edit Raw JSON</summary>
                        <div class="field" style="margin-top:10px;">
                            <textarea id="raw-spec-json" class="textarea code-editor" spellcheck="false">${esc(JSON.stringify(currentSpec, null, 2))}</textarea>
                            <span class="mono" style="font-size:10.5px;color:var(--ink-muted);">Valid edits sync back into the visual form above automatically.</span>
                        </div>
                    </details>
                </div>

                <div class="studio-right">
                    <div class="clean-card" style="margin:0;display:flex;flex-direction:column;gap:12px;">
                        <div class="inline-row" style="justify-content:space-between;">
                            <span class="aside-label" style="margin:0;">Blueprint Canvas</span>
                            <div class="inline-row" style="gap:6px;">
                                <button type="button" class="chip-btn active" data-zoom="fit">Fit</button>
                                <button type="button" class="chip-btn" data-zoom="100">100%</button>
                                <button type="button" class="chip-btn${previewTheme === "paper" ? " active" : ""}" data-pt="paper">${icon("sun", 12)} Paper</button>
                                <button type="button" class="chip-btn${previewTheme === "dark" ? " active" : ""}" data-pt="dark">${icon("moon", 12)} Dark</button>
                                <button type="button" class="btn-primary btn-sm" id="gfx-dl-btn">${icon("download", 13)} Export .SVG</button>
                            </div>
                        </div>
                        <div id="gfx-validation-err" class="alert-bar" style="margin:0;" hidden></div>
                        <div id="gfx-preview-canvas" class="gfx-preview-canvas" data-preview-theme="${previewTheme}">
                            <div class="skeleton-card" style="height:220px;"></div>
                        </div>
                        <div class="mono" style="font-size:10.5px;color:var(--ink-muted);">
                            Deterministic theme-aware SVG — ready for RFCs, papers, READMEs, and visual dossiers.
                        </div>
                    </div>

                    ${mode === "dossier" ? `
                    <form id="dossier-publish-form" class="clean-card" style="margin:0;display:flex;flex-direction:column;gap:12px;">
                        <div class="inline-row" style="justify-content:space-between;">
                            <h3 class="clean-card-title" style="margin:0;">Write a visual briefing</h3>
                            <span class="word-meter" id="dossier-word-meter">0 / ${limits.hard_max} words</span>
                        </div>
                        <p class="field-hint" style="margin:0;">Sweet spot: 400–700 words (800 max) so anyone can grasp the core idea in one sitting.</p>
                        <div class="form-grid">
                            <div class="field full"><label>Title</label><input name="title" class="input" placeholder="Concise technical briefing title" required minlength="6"></div>
                            <div class="field"><label>Domain</label><input name="domain" class="input" placeholder="Embedded Systems" required></div>
                            <div class="field"><label>Subdomains (comma)</label><input name="subdomains" class="input" placeholder="RTOS, DMA"></div>
                            <div class="field full"><label>Overview Summary (≤${limits.summary_max} words)</label><textarea name="statement" class="textarea" style="min-height:66px;" required minlength="20"></textarea></div>
                            <div class="field full"><label>How It Works / Technical Context</label><textarea name="background" class="textarea" style="min-height:110px;" required minlength="30"></textarea></div>
                            <div class="field full"><label>Why It Matters</label><textarea name="why_it_matters" class="textarea" style="min-height:70px;" required minlength="20"></textarea></div>
                            <div class="field full"><label>Known Limitations (one per line)</label><textarea name="known_limitations" class="textarea" style="min-height:60px;"></textarea></div>
                            <div class="field full"><label>Open Questions (one per line)</label><textarea name="open_questions" class="textarea" style="min-height:60px;"></textarea></div>
                            <div class="field">
                                <label>Attach Current Diagram?</label>
                                <select name="attach_visual" class="select">
                                    <option value="how_it_works">Yes — under How It Works</option>
                                    <option value="technical_insight">Yes — under Technical Insight</option>
                                    <option value="none">No diagram</option>
                                </select>
                            </div>
                            <div class="field">
                                <label>Evidence Status</label>
                                <select name="epistemic_status" class="select">
                                    <option value="research_finding">Research finding</option>
                                    <option value="interpretation">Synthesis</option>
                                    <option value="hypothesis">Hypothesis</option>
                                    <option value="verified">Verified</option>
                                </select>
                            </div>
                        </div>
                        <button type="submit" class="btn-primary" id="publish-dossier-btn">Publish Visual Dossier</button>
                    </form>` : `
                    <div class="clean-card" style="margin:0;">
                        <div class="inline-row" style="justify-content:space-between;">
                            <div>
                                <div style="font-size:15px;font-weight:600;">Ready to embed in a briefing?</div>
                                <p class="prose" style="font-size:13px;margin-top:2px;">Write a 3-minute dossier (${limits.target_min}–${limits.target_max}w target, ${limits.hard_max}w hard cap) with this exact diagram attached.</p>
                            </div>
                            <button type="button" class="btn-secondary btn-sm" id="switch-to-dossier-btn">Attach to Dossier →</button>
                        </div>
                    </div>`}
                </div>
            </div>
        `;

        renderFormOnly();
        runPreview();

        container.querySelectorAll("[data-studio-mode]").forEach((btn) => {
            btn.addEventListener("click", () => {
                mode = btn.getAttribute("data-studio-mode");
                state.studioMode = mode;
                renderStudioShell();
            });
        });

        container.querySelector("#switch-to-dossier-btn")?.addEventListener("click", () => {
            mode = "dossier";
            state.studioMode = "dossier";
            renderStudioShell();
        });

        container.querySelector("#studio-template-select").addEventListener("change", (e) => {
            const tpl = templates.find((t) => t.id === e.target.value);
            if (!tpl) return;
            selectedTplId = tpl.id;
            currentSpec = cloneSpec(tpl.spec);
            renderFormOnly();
            runPreview();
        });

        container.querySelectorAll("[data-zoom]").forEach((btn) => {
            btn.addEventListener("click", () => {
                const z = btn.getAttribute("data-zoom");
                container.querySelectorAll("[data-zoom]").forEach((b) => b.classList.toggle("active", b === btn));
                const canvas = container.querySelector("#gfx-preview-canvas");
                if (canvas) canvas.classList.toggle("zoom-100", z === "100");
            });
        });

        container.querySelectorAll("[data-pt]").forEach((btn) => {
            btn.addEventListener("click", () => {
                previewTheme = btn.getAttribute("data-pt");
                container.querySelectorAll("[data-pt]").forEach((b) => b.classList.toggle("active", b === btn));
                const canvas = container.querySelector("#gfx-preview-canvas");
                if (canvas) canvas.setAttribute("data-preview-theme", previewTheme);
            });
        });

        container.querySelector("#gfx-dl-btn").addEventListener("click", () => {
            if (!lastValidSvg) return;
            const slug = (currentSpec.title || "gripc0re-diagram").toLowerCase().replace(/[^a-z0-9]+/g, "-");
            downloadSvgMarkup(lastValidSvg, `${slug}.svg`);
            toast(`Exported ${slug}.svg`);
        });

        const rawDetails = container.querySelector("#raw-json-details");
        rawDetails.addEventListener("toggle", () => { rawJsonOpen = rawDetails.open; });
        const rawTa = container.querySelector("#raw-spec-json");
        rawTa.addEventListener("input", debounce(() => {
            const errEl = container.querySelector("#gfx-validation-err");
            try {
                const parsed = JSON.parse(rawTa.value);
                currentSpec = parsed;
                if (errEl) errEl.hidden = true;
                renderFormOnly();
                runPreview();
            } catch (err) {
                if (errEl) {
                    errEl.hidden = false;
                    errEl.textContent = `JSON syntax error: ${err.message}`;
                }
            }
        }, 260));

        const dForm = container.querySelector("#dossier-publish-form");
        if (dForm) {
            const meter = container.querySelector("#dossier-word-meter");
            const updateWords = () => {
                const fd = new FormData(dForm);
                const total = countWords(fd.get("statement"))
                    + countWords(fd.get("background"))
                    + countWords(fd.get("why_it_matters"))
                    + countWords(fd.get("known_limitations"))
                    + countWords(fd.get("open_questions"));
                meter.textContent = `${total} / ${limits.hard_max}W`;
                meter.className = `word-meter ${total > limits.hard_max ? "over" : total > 750 ? "warn" : total >= limits.target_min ? "ok" : ""}`;
            };
            dForm.addEventListener("input", updateWords);

            dForm.addEventListener("submit", async (e) => {
                e.preventDefault();
                if (!state.auth.authenticated) {
                    return requireAuthPrompt("Sign in to publish a Visual Dossier.");
                }
                const fd = new FormData(dForm);
                const attach = fd.get("attach_visual");
                if (attach !== "none" && lastError) {
                    toast("Fix the diagram validation error before publishing.");
                    return;
                }
                const btn = container.querySelector("#publish-dossier-btn");
                btn.disabled = true;
                btn.textContent = "Publishing…";
                try {
                    const created = await api("/api/problems", {
                        method: "POST",
                        body: JSON.stringify({
                            title: fd.get("title"),
                            domain: fd.get("domain"),
                            subdomains: csvToArr(fd.get("subdomains")),
                            statement: fd.get("statement"),
                            background: fd.get("background"),
                            why_it_matters: fd.get("why_it_matters"),
                            known_limitations: linesToArr(fd.get("known_limitations")),
                            open_questions: linesToArr(fd.get("open_questions")),
                            epistemic_status: fd.get("epistemic_status"),
                            scope_level: "intermediate",
                            status: "open",
                        }),
                    });
                    if (attach !== "none") {
                        await api(`/api/problems/${encodeURIComponent(created.slug)}/visuals`, {
                            method: "POST",
                            body: JSON.stringify({ placement: attach, spec: currentSpec }),
                        });
                    }
                    toast("Visual Dossier published", true);
                    window.location.hash = `#/dossiers/${created.slug}`;
                } catch (err) {
                    toast(err.message);
                } finally {
                    btn.disabled = false;
                    btn.textContent = "Publish Visual Dossier";
                }
            });
        }
    }

    renderStudioShell();
}
