/* Workbench — Professional Workspace (Trays | Investigations | Graphics Studio | AI Research) */

import { api } from "../api.js";
import { state } from "../state.js";
import { refreshAuth, requireAuthPrompt, setView, showError, toast } from "../components/ui.js";
import { mountGraphicsStudio } from "./graphics_studio.js";
import { csvToArr, esc, fmtDate, icon, linesToArr, statusClass } from "../utils.js";

export async function renderWorkbench() {
    const tab = state.workbenchTab || "trays";

    const root = setView(`
        <section class="hero-compact" style="margin-bottom:20px;">
            <h1 class="h1">Your workbench</h1>
            <p class="subtitle">Keep weekend reading trays, jot down messy bench notes, sketch clean diagrams, or ask your own AI key for a second opinion.</p>
        </section>

        <div class="lens-bar" role="tablist" aria-label="Workbench tools">
            <button type="button" class="lens-pill${tab === "trays" ? " active" : ""}" data-wb-tab="trays">${icon("bookmark", 13)} Bench trays</button>
            <button type="button" class="lens-pill${tab === "investigations" ? " active" : ""}" data-wb-tab="investigations">${icon("flask", 13)} Bench notes</button>
            <button type="button" class="lens-pill${tab === "studio" ? " active" : ""}" data-wb-tab="studio">${icon("diagram", 13)} Graphics studio</button>
            <button type="button" class="lens-pill${tab === "ai" ? " active" : ""}" data-wb-tab="ai">${icon("spark", 13)} AI partner</button>
        </div>

        <div id="wb-body"></div>
    `);

    root.querySelectorAll("[data-wb-tab]").forEach((btn) => {
        btn.addEventListener("click", () => {
            state.workbenchTab = btn.getAttribute("data-wb-tab");
            renderWorkbench();
        });
    });

    const body = document.getElementById("wb-body");
    if (tab === "studio") {
        await mountGraphicsStudio(body);
    } else if (tab === "investigations") {
        await mountInvestigations(body);
    } else if (tab === "ai") {
        await mountAIResearch(body);
    } else {
        await mountTrays(body);
    }
}

async function mountTrays(container) {
    if (!state.auth.authenticated) {
        container.innerHTML = `
            <div class="empty-state">
                <span style="max-width:460px;">Your bench is clear right now. Create a quick account so your saved rabbit holes and notes stay waiting for you.</span>
                <div class="inline-row"><a href="#/register" class="btn-primary btn-accent">Save your spot</a><a href="#/explore" class="btn-secondary">Explore rabbit holes</a></div>
            </div>
        `;
        return;
    }

    const trays = await api("/api/trays");
    container.innerHTML = `
        <form id="wb-new-tray" class="inline-row" style="margin-bottom:18px;max-width:520px;flex-wrap:nowrap;">
            <input name="name" class="input" placeholder="New tray name (e.g. RTOS Timing)" required maxlength="80">
            <button type="submit" class="btn-solid">${icon("plus", 14)} Create tray</button>
        </form>
        ${trays.length ? `<div class="tray-grid">${trays.map((t) => `
            <div class="tray-card">
                <div class="inline-row" style="justify-content:space-between;">
                    <h3 class="clean-card-title" style="margin:0;">${esc(t.name)}</h3>
                    <button type="button" class="ghost-link" data-del-tray="${t.id}" title="Delete tray" style="color:var(--ink-3);">${icon("x", 14)}</button>
                </div>
                ${t.description ? `<p class="prose" style="font-size:13px;">${esc(t.description)}</p>` : ""}
                <div class="mono" style="font-size:11px;color:var(--ink-3);">${t.items.length} saved item${t.items.length === 1 ? "" : "s"}</div>
                ${t.items.map((it) => `
                    <div class="ref-row" style="padding:8px 0;">
                        <div class="inline-row" style="justify-content:space-between;">
                            <a href="#/dossiers/${esc(it.problem_slug)}" style="font-weight:500;font-size:13px;color:var(--accent);">${esc(it.problem_title)}</a>
                            <button type="button" class="ghost-link" data-del-item="${t.id}:${it.id}" style="font-size:11px;color:var(--ink-3);">remove</button>
                        </div>
                        ${it.note ? `<p class="prose" style="font-size:12.5px;margin-top:3px;">${esc(it.note)}</p>` : ""}
                    </div>
                `).join("") || `<p class="prose" style="font-size:12.5px;color:var(--ink-3);">Empty — save any dossier from Explore.</p>`}
            </div>
        `).join("")}</div>` : `<div class="empty-state"><span style="max-width:500px;">Your bench is clear right now. Whenever a problem in Explore or the Spark Deck makes you think 'wait, how does that work?', toss it here for the weekend.</span><a href="#/explore" class="btn-secondary">Explore rabbit holes</a></div>`}
    `;

    container.querySelector("#wb-new-tray").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        await api("/api/trays", { method: "POST", body: JSON.stringify({ name: fd.get("name"), description: "" }) });
        toast("Tray created");
        mountTrays(container);
    });
    container.querySelectorAll("[data-del-tray]").forEach((b) => b.addEventListener("click", async () => {
        await api(`/api/trays/${b.getAttribute("data-del-tray")}`, { method: "DELETE" });
        toast("Tray deleted");
        mountTrays(container);
    }));
    container.querySelectorAll("[data-del-item]").forEach((b) => b.addEventListener("click", async () => {
        const [tid, iid] = b.getAttribute("data-del-item").split(":");
        await api(`/api/trays/${tid}/items/${iid}`, { method: "DELETE" });
        mountTrays(container);
    }));
}

async function mountInvestigations(container) {
    const [publicInvs, myInvs, problems] = await Promise.all([
        api("/api/investigations"),
        state.auth.authenticated ? api("/api/investigations?mine=true") : Promise.resolve([]),
        api("/api/problems"),
    ]);

    const prefill = state.prefillProblemSlug || "";
    const showComposerInitially = Boolean(prefill);
    if (prefill) state.prefillProblemSlug = null;

    container.innerHTML = `
        <div class="inline-row" style="justify-content:space-between;margin-bottom:16px;">
            <p class="prose" style="font-size:13.5px;margin:0;">Structured lab logs with objective, hypothesis, methodology, results, and documented failures.</p>
            <button type="button" class="btn-solid" id="toggle-inv-form">${icon("plus", 14)} New Investigation</button>
        </div>

        <form id="inv-create-form" class="clean-card" style="margin-bottom:20px;"${showComposerInitially ? "" : " hidden"}>
            <h3 class="clean-card-title" style="margin-bottom:12px;">New Lab Investigation</h3>
            <div class="form-grid">
                <div class="field full"><label>Title</label><input name="title" class="input" required minlength="6" placeholder="e.g. Zero-copy DMA ring jitter on STM32H7"></div>
                <div class="field"><label>Domain</label><input name="domain" class="input" required placeholder="Embedded Systems"></div>
                <div class="field">
                    <label>Linked Dossier (optional)</label>
                    <select name="problem_slug" class="select">
                        <option value="">None</option>
                        ${problems.map((p) => `<option value="${esc(p.slug)}"${p.slug === prefill ? " selected" : ""}>${esc(p.title)}</option>`).join("")}
                    </select>
                </div>
                <div class="field full"><label>Objective</label><textarea name="objective" class="textarea" style="min-height:60px;" required></textarea></div>
                <div class="field full"><label>Hypothesis</label><textarea name="hypothesis" class="textarea" style="min-height:60px;"></textarea></div>
                <div class="field full"><label>Methodology</label><textarea name="methodology" class="textarea" style="min-height:70px;" required></textarea></div>
                <div class="field full"><label>Tools &amp; Components (comma)</label><input name="tools_components" class="input" placeholder="STM32H7, Saleae Logic 8, OpenOCD"></div>
                <div class="field"><label>What happened (results)</label><textarea name="results" class="textarea" style="min-height:70px;"></textarea></div>
                <div class="field"><label>Failures &amp; limitations</label><textarea name="failures" class="textarea" style="min-height:70px;"></textarea><span class="field-hint">What broke, drifted, or didn't match expectations? Sharing dead ends saves the next builder a weekend.</span></div>
                <div class="field full"><label>Observations &amp; Conclusions</label><textarea name="conclusions" class="textarea" style="min-height:60px;"></textarea></div>
                <div class="field full"><label>References (one URL or citation per line)</label><textarea name="references" class="textarea" style="min-height:54px;"></textarea></div>
                <div class="field full">
                    <label style="display:inline-flex;align-items:center;gap:8px;text-transform:none;letter-spacing:0;font-size:13px;">
                        <input type="checkbox" name="submit_for_review" checked> Submit immediately for peer review
                    </label>
                </div>
                <div class="field full"><button type="submit" class="btn-solid">Save Investigation</button></div>
            </div>
        </form>

        ${myInvs.length ? `
        <h2 class="h2" style="font-size:18px;margin-bottom:10px;">Your Investigations</h2>
        <div class="problem-grid" style="margin-bottom:24px;">
            ${myInvs.map(invCard).join("")}
        </div>` : ""}

        <h2 class="h2" style="font-size:18px;margin-bottom:10px;">Shared bench notes</h2>
        ${publicInvs.length ? `<div class="problem-grid">${publicInvs.map(invCard).join("")}</div>` : `<div class="empty-state"><span style="max-width:500px;">No bench notes yet. You don't need a finished project to start—a simulation test, a weird oscilloscope reading, or a failed attempt is plenty.</span><button type="button" class="btn-secondary" id="empty-start-note">Start your first note</button></div>`}
    `;

    const form = container.querySelector("#inv-create-form");
    const openComposer = () => {
        if (!state.auth.authenticated) return requireAuthPrompt("Create a quick account so your bench notes and drafts stay saved right here.");
        form.hidden = !form.hidden;
    };
    container.querySelector("#toggle-inv-form").addEventListener("click", openComposer);
    container.querySelector("#empty-start-note")?.addEventListener("click", openComposer);

    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        if (!state.auth.authenticated) return requireAuthPrompt();
        const fd = new FormData(form);
        try {
            const created = await api("/api/investigations", {
                method: "POST",
                body: JSON.stringify({
                    title: fd.get("title"),
                    domain: fd.get("domain"),
                    problem_slug: fd.get("problem_slug") || null,
                    objective: fd.get("objective"),
                    hypothesis: fd.get("hypothesis") || "",
                    methodology: fd.get("methodology"),
                    tools_components: csvToArr(fd.get("tools_components")),
                    implementation: "",
                    results: fd.get("results") || "",
                    failures: fd.get("failures") || "",
                    observations: "",
                    references: linesToArr(fd.get("references")),
                    conclusions: fd.get("conclusions") || "",
                    future_possibilities: "",
                    submit_for_review: fd.get("submit_for_review") === "on",
                }),
            });
            toast("Investigation saved");
            window.location.hash = `#/investigations/${created.slug}`;
        } catch (err) { showError(err.message); }
    });
}

function invCard(i) {
    return `
        <a href="#/investigations/${esc(i.slug)}" class="p-card" style="text-decoration:none;">
            <div class="inline-row" style="justify-content:space-between;">
                <span class="mono" style="font-size:10.5px;color:var(--ink-3);text-transform:uppercase;">${esc(i.domain)}</span>
                <span class="status-pill ${statusClass(i.status)}">${esc(i.status.replace("_", " "))}</span>
            </div>
            <h3 class="p-card-title">${esc(i.title)}</h3>
            <p class="p-card-statement">${esc(i.objective)}</p>
            <div class="p-card-foot">
                <span>@${esc(i.author_username)}</span>
                <span>${fmtDate(i.created_at)}</span>
            </div>
        </a>
    `;
}

async function mountAIResearch(container) {
    if (!state.auth.authenticated) {
        container.innerHTML = `
            <div class="empty-state">
                <span style="max-width:500px;">Want an AI research partner while you read? Connect your own Gemini, OpenAI, Anthropic, or OpenRouter key—stored encrypted on your machine, billed only to your own quota.</span>
                <a href="#/register" class="btn-primary btn-accent">Create free account</a>
            </div>
        `;
        return;
    }

    const [creds, problems] = await Promise.all([
        api("/api/byok/credentials"),
        api("/api/problems"),
    ]);

    if (!creds.length) {
        container.innerHTML = `
            <div class="empty-state">
                <span style="max-width:500px;">Want an AI research partner while you read? Connect your own Gemini, OpenAI, Anthropic, or OpenRouter key—stored encrypted on your machine, billed only to your own quota.</span>
                <a href="#/settings" class="btn-primary btn-accent">${icon("settings", 14)} Connect a key</a>
            </div>
        `;
        return;
    }

    container.innerHTML = `
        <div class="clean-card" style="display:flex;flex-direction:column;gap:14px;max-width:780px;">
            <div class="inline-row" style="justify-content:space-between;">
                <h2 class="h2" style="margin:0;">${icon("spark", 15)} Research Assistant</h2>
                <a href="#/settings" class="btn-ghost btn-sm">Manage keys →</a>
            </div>
            <form id="wb-ai-form" class="field" style="gap:10px;">
                <div class="form-grid">
                    <div class="field">
                        <label>Provider &amp; Model</label>
                        <select name="provider" class="select">${creds.map((c) => `<option value="${esc(c.provider)}">${esc(c.provider)} — ${esc(c.preferred_model)} (${esc(c.key_mask)})</option>`).join("")}</select>
                    </div>
                    <div class="field">
                        <label>Task</label>
                        <select name="task_type" class="select">
                            <option value="plan_experiment">Plan experiment</option>
                            <option value="gap_analysis">Explore gaps</option>
                            <option value="explain">Explain mechanism</option>
                            <option value="summarize">Summarize claims</option>
                        </select>
                    </div>
                    <div class="field full">
                        <label>Dossier Context (optional)</label>
                        <select name="problem_slug" class="select">
                            <option value="">General engineering question</option>
                            ${problems.map((p) => `<option value="${esc(p.slug)}">${esc(p.title)}</option>`).join("")}
                        </select>
                    </div>
                    <div class="field full">
                        <label>Prompt</label>
                        <textarea name="prompt" class="textarea" style="min-height:90px;" placeholder="Compare trade-offs, design a bench test, or probe edge cases…" required></textarea>
                    </div>
                </div>
                <div><button type="submit" class="btn-solid" id="wb-ai-run">Run with my key</button></div>
            </form>
            <div id="wb-ai-out" hidden></div>
        </div>
    `;

    container.querySelector("#wb-ai-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const btn = container.querySelector("#wb-ai-run");
        const out = container.querySelector("#wb-ai-out");
        const fd = new FormData(e.target);
        btn.disabled = true;
        btn.textContent = "Running…";
        try {
            const res = await api("/api/byok/assist", {
                method: "POST",
                body: JSON.stringify({
                    provider: fd.get("provider"),
                    task_type: fd.get("task_type"),
                    problem_slug: fd.get("problem_slug") || null,
                    prompt: fd.get("prompt"),
                }),
            });
            out.hidden = false;
            out.innerHTML = `<div class="ai-output">${esc(res.text)}</div><div class="ref-meta" style="margin-top:6px;">${esc(res.provider)} / ${esc(res.model)} · ${res.latency_ms}ms${res.input_tokens ? ` · ${res.input_tokens}/${res.output_tokens} tok` : ""}</div><div class="mono" style="font-size:10.5px;color:var(--ink-3);">${esc(res.disclaimer)}</div>`;
        } catch (err) {
            out.hidden = false;
            out.innerHTML = `<div class="alert-bar" style="margin:0;">${esc(err.message)}</div>`;
        } finally {
            btn.disabled = false;
            btn.textContent = "Run with my key";
        }
    });
}

export async function renderInvestigationDetail(slug) {
    const inv = await api(`/api/investigations/${encodeURIComponent(slug)}`);
    const isOwner = state.auth.authenticated && state.auth.user.username === inv.author_username;

    const root = setView(`
        <div class="dossier-article" style="max-width:780px;">
            <a href="#/workbench" class="crumb" id="back-to-invs">${icon("arrowLeft", 13)} Back to Workbench</a>
            <div class="article-kicker">
                <span>${esc(inv.domain)}</span>
                <span>·</span>
                <span class="status-pill ${statusClass(inv.status)}">${esc(inv.status.replace("_", " "))}</span>
            </div>
            <h1 class="article-title">${esc(inv.title)}</h1>
            <div class="ref-meta" style="margin-bottom:20px;">by <a href="#/profile/${esc(inv.author_username)}" style="color:var(--accent);">@${esc(inv.author_username)}</a> · ${fmtDate(inv.created_at)}${inv.problem_slug ? ` · Linked: <a href="#/dossiers/${esc(inv.problem_slug)}" style="color:var(--c-bridge);">${esc(inv.problem_title || inv.problem_slug)}</a>` : ""}</div>

            <div class="hairline-row"><p class="mini-label">Goal</p><p class="prose">${esc(inv.objective)}</p></div>
            ${inv.hypothesis ? `<div class="hairline-row"><p class="mini-label">What we expected</p><p class="prose">${esc(inv.hypothesis)}</p></div>` : ""}
            <div class="hairline-row"><p class="mini-label">Bench setup &amp; how we tested</p><p class="prose">${esc(inv.methodology)}</p></div>
            ${inv.results ? `<div class="hairline-row"><p class="mini-label good">What happened</p><p class="prose">${esc(inv.results)}</p></div>` : ""}
            ${inv.failures ? `<div class="hairline-row"><p class="mini-label bad">What broke or surprised us</p><p class="prose">${esc(inv.failures)}</p></div>` : ""}
            ${inv.conclusions ? `<div class="hairline-row"><p class="mini-label">Takeaways</p><p class="prose">${esc(inv.conclusions)}</p></div>` : ""}

            ${isOwner && inv.status === "draft" ? `<div style="margin:18px 0;"><button type="button" class="btn-solid" id="inv-submit-btn">Submit for peer review</button></div>` : ""}

            <section class="article-section">
                <h2 class="h2">Peer Reviews (${(inv.reviews || []).length})</h2>
                ${(inv.reviews || []).map((r) => `
                    <div class="ref-row">
                        <div class="inline-row"><strong style="font-size:13px;">@${esc(r.reviewer_username)}</strong><span class="status-pill ${statusClass(r.decision === "approve" ? "approved" : r.decision)}">${esc(r.decision)}</span><span class="mono" style="font-size:11px;color:var(--ink-3);">accuracy ${r.technical_accuracy}/5 · repro ${r.reproducibility}/5</span></div>
                        <p class="prose" style="font-size:13.5px;margin-top:4px;">${esc(r.comment)}</p>
                    </div>
                `).join("") || `<p class="prose" style="font-size:13.5px;">No reviews yet.</p>`}

                ${state.auth.authenticated && !isOwner ? `
                <form id="inv-review-form" class="clean-card" style="margin-top:16px;">
                    <h3 class="clean-card-title" style="margin-bottom:10px;">Submit Peer Review</h3>
                    <div class="form-grid">
                        <div class="field"><label>Decision</label><select name="decision" class="select"><option value="comment">Comment</option><option value="approve">Approve</option><option value="request_changes">Request changes</option><option value="reject">Reject</option></select></div>
                        <div class="field"><label>Technical Accuracy (1–5)</label><input name="technical_accuracy" type="number" min="1" max="5" value="4" class="input"></div>
                        <div class="field"><label>Reproducibility (1–5)</label><input name="reproducibility" type="number" min="1" max="5" value="4" class="input"></div>
                        <div class="field full"><label>Review Comment</label><textarea name="comment" class="textarea" required minlength="10"></textarea></div>
                        <div class="field full"><button type="submit" class="btn-solid">Post review</button></div>
                    </div>
                </form>` : ""}
            </section>
        </div>
    `);

    root.querySelector("#back-to-invs").addEventListener("click", () => { state.workbenchTab = "investigations"; });
    root.querySelector("#inv-submit-btn")?.addEventListener("click", async () => {
        try {
            await api(`/api/investigations/${encodeURIComponent(slug)}/submit`, { method: "POST" });
            toast("Submitted for peer review");
            renderInvestigationDetail(slug);
        } catch (err) { toast(err.message); }
    });
    root.querySelector("#inv-review-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
            await api(`/api/investigations/${encodeURIComponent(slug)}/reviews`, {
                method: "POST",
                body: JSON.stringify({
                    decision: fd.get("decision"),
                    technical_accuracy: Number(fd.get("technical_accuracy")),
                    reproducibility: Number(fd.get("reproducibility")),
                    comment: fd.get("comment"),
                }),
            });
            await refreshAuth();
            toast("Peer review recorded", true);
            renderInvestigationDetail(slug);
        } catch (err) { toast(err.message); }
    });
}
