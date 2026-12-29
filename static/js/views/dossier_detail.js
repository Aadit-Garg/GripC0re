/* Visual Dossier Reading View — Warm, Clear, Conversational Technical Briefing */

import { api } from "../api.js";
import { state } from "../state.js";
import {
    bindSvgDownloads,
    openDrawer,
    openEpistemicModal,
    openReportModal,
    openSaveModal,
    renderGfxFigure,
    requireAuthPrompt,
    setView,
    showError,
    toast,
} from "../components/ui.js";
import { esc, estimateReadMin, fmtDate, icon, labelEp, labelRel, labelVer, safeUrl, statusClass } from "../utils.js";

function hostnameOf(url) {
    try {
        return new URL(url).hostname.replace(/^www\./, "");
    } catch (_) {
        return "";
    }
}

export async function renderDossierDetail(slug) {
    const [p, invs, quests] = await Promise.all([
        api(`/api/problems/${encodeURIComponent(slug)}`),
        api(`/api/investigations?problem_slug=${encodeURIComponent(slug)}`),
        api("/api/quests").catch(() => []),
    ]);
    const creds = state.auth.authenticated ? await api("/api/byok/credentials").catch(() => []) : [];
    const readMin = estimateReadMin(p.word_count || 260);
    const figTotal = (p.visuals || []).length;
    const relatedQuest = quests.find((q) => q.domain.toLowerCase() === p.domain.toLowerCase()) || quests[0] || null;

    let figCounter = 0;
    const renderVisualGroup = (placementList) =>
        (p.visuals || [])
            .filter((v) => placementList.includes(v.placement))
            .map((v) => renderGfxFigure(v, ++figCounter))
            .join("");

    const root = setView(`
        <article class="dossier-shell">
            <div class="dossier-topbar">
                <a href="#/explore" class="crumb">${icon("arrowLeft", 13)} Explore · ${esc(p.domain)}</a>
                <div class="inline-row" style="gap:6px;">
                    <button type="button" class="btn-secondary btn-sm" id="detail-ai-toggle">${icon("spark", 13)} Ask AI (BYOK)</button>
                    <button type="button" class="btn-secondary btn-sm" id="detail-save-btn">${icon("bookmark", 13)} Save to bench</button>
                    <button type="button" class="btn-ghost btn-sm" id="report-prob-btn" title="Spot an issue? Let us know">${icon("alert", 13)}</button>
                </div>
            </div>

            <div class="dossier-prose-col">
                <div class="reading-line">
                    <span class="cat-pill">${esc(p.domain)}</span>
                    <span>·</span>
                    <span>${readMin} min read</span>
                    <span>·</span>
                    <span>${p.word_count || 0} words (kept concise on purpose)</span>
                    ${figTotal ? `<span>·</span><span>${figTotal} diagram${figTotal === 1 ? "" : "s"}</span>` : ""}
                    <span>·</span>
                    <button type="button" id="ep-info-btn" style="color:var(--ink-secondary);text-decoration:underline dotted;">${esc(labelEp(p.epistemic_status))}</button>
                </div>

                <h1 class="article-title">${esc(p.title)}</h1>
                <p class="article-lead">${esc(p.statement)}</p>

                <h2 class="sec-heading">What's actually happening</h2>
                <p class="prose">${esc(p.background)}</p>
            </div>

            ${renderVisualGroup(["how_it_works", "overview"])}

            <div class="dossier-prose-col">
                <section class="article-section">
                    <h2 class="sec-heading">Why it's worth poking at</h2>
                    <p class="prose">${esc(p.why_it_matters)}</p>
                </section>

                ${p.open_questions.length ? `
                <section class="article-section">
                    <h2 class="sec-heading">Questions still open</h2>
                    <div class="callout"><ul class="clean-list">${p.open_questions.map((q) => `<li>${esc(q)}</li>`).join("")}</ul></div>
                </section>` : ""}

                ${p.known_limitations.length ? `
                <section class="article-section">
                    <h2 class="sec-heading">Where existing fixes hit a wall</h2>
                    <div class="callout warn"><ul class="clean-list">${p.known_limitations.map((l) => `<li>${esc(l)}</li>`).join("")}</ul></div>
                </section>` : ""}
            </div>

            ${renderVisualGroup(["technical_insight"])}

            <div class="dossier-prose-col">
                <section class="article-section">
                    <h2 class="sec-heading">How people tackle it today</h2>
                    ${p.approaches.map((a) => `
                        <div class="hairline-row">
                            <div class="inline-row" style="justify-content:space-between;">
                                <h3 class="clean-card-title">${esc(a.name)}</h3>
                                <span class="inline-row" style="gap:8px;">
                                    <span class="domain-badge">${esc(a.maturity)}</span>
                                    ${safeUrl(a.source_url) ? `<a href="${esc(safeUrl(a.source_url))}" target="_blank" rel="noopener noreferrer" style="font-size:12px;color:var(--sig-bridge);">Source ${icon("external", 11)}</a>` : ""}
                                </span>
                            </div>
                            <p class="prose" style="font-size:0.96rem;margin-top:6px;">${esc(a.summary)}</p>
                            <div class="two-col">
                                <div><p class="mini-label good">What works well</p><ul class="clean-list" style="font-size:0.92rem;">${a.strengths.map((s) => `<li>${esc(s)}</li>`).join("")}</ul></div>
                                <div><p class="mini-label bad">Trade-offs &amp; friction</p><ul class="clean-list" style="font-size:0.92rem;">${a.limitations.map((l) => `<li>${esc(l)}</li>`).join("")}</ul></div>
                            </div>
                        </div>
                    `).join("") || `<p class="prose">No approaches documented yet—if you know a good one, share it in Bench Notes.</p>`}
                </section>

                ${p.experiments.length ? `
                <section class="article-section">
                    <h2 class="sec-heading">Weekend experiments to try</h2>
                    ${p.experiments.map((e) => `
                        <div class="hairline-row">
                            <div class="inline-row" style="justify-content:space-between;">
                                <h3 class="clean-card-title">${esc(e.title)}</h3>
                                <span class="sig-tag sig-tag-opportunity">${esc(e.effort_estimate)}</span>
                            </div>
                            <p class="prose" style="font-size:0.96rem;margin:6px 0 10px;">${esc(e.objective)}</p>
                            <p class="mini-label">How to try it</p>
                            <p class="prose" style="font-size:0.94rem;">${esc(e.methodology)}</p>
                            <p class="mini-label good" style="margin-top:10px;">What tells you it worked</p>
                            <p class="prose" style="font-size:0.94rem;">${esc(e.success_metric)}</p>
                        </div>
                    `).join("")}
                </section>` : ""}

                ${invs.length ? `
                <section class="article-section">
                    <h2 class="sec-heading">Notes from the bench</h2>
                    ${invs.map((i) => `
                        <div class="hairline-row inline-row" style="justify-content:space-between;">
                            <div>
                                <a href="#/investigations/${esc(i.slug)}" class="ref-link">${esc(i.title)} →</a>
                                <div class="ref-meta">by @${esc(i.author_username)} · ${fmtDate(i.created_at)}</div>
                            </div>
                            <span class="status-pill ${statusClass(i.status)}">${esc(i.status)}</span>
                        </div>
                    `).join("")}
                </section>` : ""}

                <!-- Welcoming End-of-Article Invitation -->
                <section class="next-step-bar" aria-label="Try it yourself">
                    <div style="flex:1;min-width:220px;">
                        <div class="eyebrow" style="margin-bottom:4px;">Try it yourself</div>
                        <div style="font-size:17px;font-weight:600;letter-spacing:-0.015em;">${relatedQuest ? esc(relatedQuest.title) : "Ready to poke at this?"}</div>
                        <p style="font-size:13px;color:var(--ink-secondary);margin-top:4px;">Half-working prototypes, simulations, and dead ends count.${relatedQuest ? ` Quick quest earns +${relatedQuest.xp_reward} XP / +${relatedQuest.gp_reward} GP.` : ""}</p>
                    </div>
                    <div class="inline-row">
                        <a href="#/challenges" class="btn-primary btn-accent">${icon("trophy", 14)} Try a quick Weekend Quest</a>
                        <button type="button" class="btn-secondary" id="next-start-inv">${icon("flask", 14)} Start Bench Notes</button>
                    </div>
                </section>

                <section class="article-section">
                    <div class="inline-row" style="justify-content:space-between;margin-bottom:8px;">
                        <h2 class="sec-heading" style="margin:0;">Sources &amp; further reading</h2>
                        <button type="button" class="btn-ghost btn-sm" id="toggle-ref">${icon("plus", 13)} Add a source</button>
                    </div>
                    <form id="add-ref-form" class="inline-form" hidden>
                        <div class="form-grid">
                            <div class="field full"><label>Title</label><input name="title" class="input" required></div>
                            <div class="field"><label>Authors or organization</label><input name="authors_or_org" class="input" required></div>
                            <div class="field"><label>Type</label><select name="source_type" class="select"><option value="paper">Paper</option><option value="repo">Repository</option><option value="docs">Documentation</option><option value="spec">Spec</option><option value="article">Article</option></select></div>
                            <div class="field full"><label>Link (https://)</label><input name="url" type="url" class="input" required></div>
                            <div class="field"><label>Identifier (optional)</label><input name="identifier" class="input" placeholder="arXiv:…"></div>
                            <div class="field"><label>Year (optional)</label><input name="year" type="number" class="input"></div>
                            <div class="field full"><label>Why this link helps</label><textarea name="note" class="textarea" style="min-height:54px;"></textarea></div>
                            <div class="field full"><button type="submit" class="btn-primary">Share source for review</button></div>
                        </div>
                    </form>
                    ${p.references.map((r, i) => {
                        const href = safeUrl(r.url);
                        const host = hostnameOf(href);
                        return `
                        <div class="ref-row">
                            <div class="inline-row" style="align-items:baseline;flex-wrap:nowrap;">
                                <span class="mono" style="font-size:11.5px;color:var(--ink-muted);flex-shrink:0;">[${i + 1}]</span>
                                <div style="flex:1;">
                                    ${href ? `<a class="ref-link" href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(r.title)} ${icon("external", 11)}</a>` : `<span class="ref-link">${esc(r.title)}</span>`}
                                    <div class="ref-meta">
                                        ${esc(r.authors_or_org)}${r.year ? ` (${esc(r.year)})` : ""}${r.identifier ? ` · ${esc(r.identifier)}` : ""} · ${esc(labelVer(r.verification_status))}
                                        ${host ? ` <span class="domain-badge" style="margin-left:4px;">${esc(host)}</span>` : ""}
                                    </div>
                                    ${r.note ? `<p class="prose" style="font-size:0.88rem;margin-top:4px;">${esc(r.note)}</p>` : ""}
                                </div>
                            </div>
                        </div>`;
                    }).join("")}
                </section>

                ${p.connections.length ? `
                <section class="article-section">
                    <h2 class="sec-heading">Related rabbit holes</h2>
                    ${p.connections.map((c) => `
                        <div class="hairline-row">
                            <div class="inline-row" style="justify-content:space-between;">
                                <a href="#/dossiers/${esc(c.related_slug)}" class="ref-link" style="color:var(--sig-bridge);">${esc(c.related_title)} →</a>
                                <span class="domain-badge">${esc(labelRel(c.relationship_type))}</span>
                            </div>
                            <p class="prose" style="font-size:0.9rem;margin-top:4px;">${esc(c.rationale)}</p>
                        </div>
                    `).join("")}
                </section>` : ""}
            </div>
        </article>
    `);

    bindSvgDownloads(root);
    document.getElementById("ep-info-btn").addEventListener("click", openEpistemicModal);
    document.getElementById("detail-save-btn").addEventListener("click", () => openSaveModal(p.slug, p.title));
    document.getElementById("report-prob-btn").addEventListener("click", () => openReportModal("problem", p.slug));

    document.getElementById("next-start-inv").addEventListener("click", () => {
        if (!state.auth.authenticated) return requireAuthPrompt("Create a quick account so your bench notes and drafts stay saved right here.");
        state.prefillProblemSlug = p.slug;
        state.workbenchTab = "investigations";
        window.location.hash = "#/workbench";
    });

    document.getElementById("detail-ai-toggle").addEventListener("click", () => {
        const bodyHtml = !state.auth.authenticated
            ? `<p class="prose" style="font-size:14px;">Want an AI research partner while you read? Sign in and connect your own Gemini, OpenAI, Anthropic, or OpenRouter key—stored encrypted on your machine, billed only to your own quota.</p><a href="#/register" class="btn-primary btn-accent">Create free account</a>`
            : (!creds.length
                ? `<div class="empty-state" style="padding:28px 16px;"><span>Want an AI research partner while you read? Connect your own Gemini, OpenAI, Anthropic, or OpenRouter key—stored encrypted on your machine, billed only to your own quota.</span><a href="#/settings" class="btn-primary btn-sm">Connect a key</a></div>`
                : `<span class="status-pill">Uses your own API key</span>
                   <form id="drawer-ai-form" class="field" style="gap:10px;">
                       <div class="field"><label>Provider</label><select name="provider" class="select">${creds.map((c) => `<option value="${esc(c.provider)}">${esc(c.provider)} (${esc(c.preferred_model)})</option>`).join("")}</select></div>
                       <div class="field"><label>What would help?</label><select name="task_type" class="select"><option value="plan_experiment">Plan a weekend experiment</option><option value="gap_analysis">Find open gaps</option><option value="explain">Explain this more simply</option><option value="summarize">Summarize the core idea</option></select></div>
                       <div class="field"><label>Your question</label><textarea name="prompt" class="textarea" style="min-height:96px;" placeholder="Ask anything about this problem…" required></textarea></div>
                       <button type="submit" class="btn-primary" id="drawer-ai-run">Ask with my key</button>
                   </form>
                   <div id="drawer-ai-out" hidden></div>`);

        openDrawer("Ask AI while reading", bodyHtml);
        document.getElementById("drawer-ai-form")?.addEventListener("submit", async (e) => {
            e.preventDefault();
            const btn = document.getElementById("drawer-ai-run");
            const out = document.getElementById("drawer-ai-out");
            const fd = new FormData(e.target);
            btn.disabled = true;
            btn.textContent = "Thinking…";
            try {
                const res = await api("/api/byok/assist", {
                    method: "POST",
                    body: JSON.stringify({ provider: fd.get("provider"), task_type: fd.get("task_type"), prompt: fd.get("prompt"), problem_slug: p.slug }),
                });
                out.hidden = false;
                out.innerHTML = `<div class="ai-output">${esc(res.text)}</div><div class="ref-meta">${esc(res.provider)} / ${esc(res.model)} · ${res.latency_ms}ms${res.input_tokens ? ` · ${res.input_tokens}/${res.output_tokens} tok` : ""}</div><div style="font-size:11px;color:var(--ink-muted);margin-top:4px;">${esc(res.disclaimer)}</div>`;
            } catch (err) {
                out.hidden = false;
                out.innerHTML = `<div class="alert-bar" style="margin:0;">${esc(err.message)}</div>`;
            } finally {
                btn.disabled = false;
                btn.textContent = "Ask with my key";
            }
        });
    });

    const refForm = document.getElementById("add-ref-form");
    document.getElementById("toggle-ref").addEventListener("click", () => {
        if (!state.auth.authenticated) return requireAuthPrompt("Create a quick account to suggest primary sources for this briefing.");
        refForm.hidden = !refForm.hidden;
    });
    refForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(refForm);
        try {
            await api(`/api/problems/${encodeURIComponent(p.slug)}/references`, {
                method: "POST",
                body: JSON.stringify({
                    title: fd.get("title"),
                    authors_or_org: fd.get("authors_or_org"),
                    source_type: fd.get("source_type"),
                    year: fd.get("year") ? Number(fd.get("year")) : null,
                    url: fd.get("url"),
                    identifier: fd.get("identifier") || null,
                    epistemic_status: "unverified",
                    note: fd.get("note") || "",
                }),
            });
            toast("Thanks — shared for review");
            renderDossierDetail(p.slug);
        } catch (err) { showError(err.message); }
    });
}
