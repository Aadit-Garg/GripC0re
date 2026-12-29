/* Explore — The Open Late-Night Workshop Landing
 * Dismissible conversational welcome strip · Calm 4-element Dossier index cards · Signals · Spark Deck
 */

import { api } from "../api.js";
import { state } from "../state.js";
import { openSaveModal, setView, showError } from "../components/ui.js";
import { debounce, esc, estimateReadMin, icon, labelCard, renderHighlight, safeUrl } from "../utils.js";

const WELCOME_KEY = "gripc0re-welcome-collapsed";

function isWelcomeCollapsed() {
    return localStorage.getItem(WELCOME_KEY) === "1";
}

function renderWelcome(counts) {
    if (isWelcomeCollapsed()) {
        return `
            <div class="welcome-mini">
                <div class="inline-row" style="gap:12px;">
                    <span style="font-size:14.5px;font-weight:600;">Explore briefings</span>
                    <span class="masthead-stats">${counts.problems} visual dossiers · ${counts.verified_references} primary sources</span>
                </div>
                <div class="inline-row" style="gap:8px;">
                    <button type="button" class="btn-ghost btn-sm" id="welcome-expand">Show intro</button>
                    <button type="button" class="btn-secondary btn-sm" id="random-problem-btn">${icon("spark", 13)} Random problem</button>
                    <a href="#/spark" class="btn-primary btn-sm">Spark Deck</a>
                </div>
            </div>
        `;
    }

    return `
        <section class="welcome-strip">
            <div style="flex:1;min-width:260px;">
                <h1 class="welcome-title">Where strange engineering rabbit holes actually start.</h1>
                <p class="welcome-copy">Short 3-minute visual briefings on overlooked hardware and software problems—and practical ways to poke at them on a weekend.</p>
                <div class="welcome-actions">
                    <button type="button" class="btn-primary btn-accent" id="random-problem-btn">${icon("compass", 14)} Pull a random problem</button>
                    <a href="#/spark" class="btn-secondary">${icon("spark", 14)} Flip through Spark cards</a>
                </div>
            </div>
            <div style="display:flex;flex-direction:column;align-items:flex-end;gap:10px;">
                <button type="button" class="btn-ghost btn-sm" id="welcome-collapse">Hide intro</button>
                <span class="masthead-stats">${counts.problems} visual dossiers · zero login walls</span>
            </div>
        </section>
    `;
}

function bindWelcomeActions(root, problems = null) {
    root.querySelector("#welcome-collapse")?.addEventListener("click", () => {
        localStorage.setItem(WELCOME_KEY, "1");
        renderExplore().catch((e) => showError(e.message));
    });
    root.querySelector("#welcome-expand")?.addEventListener("click", () => {
        localStorage.removeItem(WELCOME_KEY);
        renderExplore().catch((e) => showError(e.message));
    });
    root.querySelector("#random-problem-btn")?.addEventListener("click", async () => {
        try {
            const list = problems && problems.length ? problems : await api("/api/problems");
            if (list.length) {
                const pick = list[Math.floor(Math.random() * list.length)];
                window.location.hash = `#/dossiers/${pick.slug}`;
            } else {
                window.location.hash = "#/spark";
            }
        } catch (_) {
            window.location.hash = "#/spark";
        }
    });
}

export async function renderExplore() {
    const tab = state.exploreTab;
    const counts = (state.meta && state.meta.counts) || { problems: 0, verified_references: 0, signals: 0 };

    const hasPrefs = Boolean(
        state.auth.authenticated
        && state.auth.profile
        && ((state.auth.profile.interests || []).length > 0 || state.auth.profile.preferred_scope)
    );
    const usePersonalized = hasPrefs && state.explorePersonalized;

    if (tab === "signals") {
        const sp = new URLSearchParams();
        if (state.signalFilters.card_type) sp.set("card_type", state.signalFilters.card_type);
        if (state.signalFilters.q) sp.set("q", state.signalFilters.q);
        if (usePersonalized) sp.set("personalized", "true");
        const signals = await api(`/api/signals?${sp.toString()}`);

        const root = setView(`
            ${renderWelcome(counts)}

            <div class="lens-bar" role="tablist" aria-label="Browse mode">
                <button type="button" class="lens-btn" data-etab="dossiers">${icon("book", 14)}<span>Visual briefings</span></button>
                <button type="button" class="lens-btn active" data-etab="signals">${icon("activity", 14)}<span>Signals &amp; notes</span></button>
            </div>

            <section class="toolbar">
                <div class="underline-tabs">
                    <button type="button" class="u-tab ${!state.signalFilters.card_type ? "active" : ""}" data-sig-type="">Everything</button>
                    ${["friction", "bridge", "deep_dive", "opportunity"].map((ct) => `
                        <button type="button" class="u-tab ${state.signalFilters.card_type === ct ? "active" : ""}" data-sig-type="${ct}">
                            <span class="dot dot-${ct}"></span>${esc(labelCard(ct))}
                        </button>
                    `).join("")}
                </div>
                <div class="search-wrap">
                    ${icon("search", 14)}
                    <input id="signal-search" type="search" class="search-field" placeholder="Search signals…" value="${esc(state.signalFilters.q)}">
                </div>
            </section>

            ${signals.length ? `
            <section class="signals-grid">
                ${signals.map((s) => {
                    const href = safeUrl(s.source_url);
                    return `
                    <article class="sig-card type-${esc(s.card_type)}">
                        <div class="card-top">
                            <span class="sig-tag sig-tag-${esc(s.card_type)}"><span class="dot dot-${esc(s.card_type)}"></span>${esc(labelCard(s.card_type))}</span>
                            <span class="domain-chip">${esc(s.domain)}</span>
                        </div>
                        <h2 class="sig-title">${esc(s.title)}</h2>
                        <p class="sig-body">${renderHighlight(s.content_snippet, s.highlight_terms)}</p>
                        <div class="card-foot">
                            ${href ? `<a href="${esc(href)}" target="_blank" rel="noopener noreferrer" class="btn-ghost btn-sm" style="padding:2px 4px;">Source ${icon("external", 12)}</a>` : `<span></span>`}
                            ${s.problem_slug ? `<a href="#/dossiers/${esc(s.problem_slug)}" style="color:var(--accent-primary);font-weight:500;">Read briefing →</a>` : ""}
                        </div>
                    </article>`;
                }).join("")}
            </section>` : `<div class="empty-state"><span>Nothing matched that search yet. Try clearing the filter to browse all signals.</span><button type="button" class="btn-secondary btn-sm" id="clear-sig-filter">Show all signals</button></div>`}
        `);

        bindWelcomeActions(root);
        root.querySelectorAll("[data-etab]").forEach((b) => b.addEventListener("click", () => {
            state.exploreTab = b.getAttribute("data-etab");
            renderExplore().catch((e) => showError(e.message));
        }));
        root.querySelectorAll("[data-sig-type]").forEach((b) => b.addEventListener("click", () => {
            state.signalFilters.card_type = b.getAttribute("data-sig-type");
            renderExplore().catch((e) => showError(e.message));
        }));
        root.querySelector("#clear-sig-filter")?.addEventListener("click", () => {
            state.signalFilters = { card_type: "", q: "" };
            renderExplore().catch((e) => showError(e.message));
        });
        document.getElementById("signal-search")?.addEventListener("input", debounce((e) => {
            state.signalFilters.q = e.target.value.trim();
            renderExplore().catch((err) => showError(err.message));
        }, 180));
        return;
    }

    const params = new URLSearchParams();
    if (state.exploreFilters.domain) params.set("domain", state.exploreFilters.domain);
    if (state.exploreFilters.q) params.set("q", state.exploreFilters.q);
    if (usePersonalized) params.set("personalized", "true");
    const problems = await api(`/api/problems?${params.toString()}`);
    const domains = (state.meta && state.meta.domains) || [];
    const prefSet = new Set(((state.auth.profile && state.auth.profile.interests) || []).map((s) => s.toLowerCase()));

    const root = setView(`
        ${renderWelcome(counts)}

        <div class="lens-bar" role="tablist" aria-label="Browse mode">
            <button type="button" class="lens-btn active" data-etab="dossiers">${icon("book", 14)}<span>Visual briefings</span></button>
            <button type="button" class="lens-btn" data-etab="signals">${icon("activity", 14)}<span>Signals &amp; notes</span></button>
            ${state.auth.authenticated ? `<span class="spacer"></span><a href="#/onboarding" class="btn-ghost btn-sm" style="margin-bottom:4px;">${hasPrefs ? "Tune feed" : "Personalize feed"}</a>` : ""}
        </div>

        <section class="toolbar">
            <div class="underline-tabs" role="tablist" aria-label="Topic filter">
                ${hasPrefs ? `<button type="button" class="u-tab ${usePersonalized && !state.exploreFilters.domain ? "active" : ""}" id="toggle-picked">${icon("spark", 12)} Picked for you</button>` : ""}
                <button type="button" class="u-tab ${!usePersonalized && !state.exploreFilters.domain ? "active" : ""}" data-domain="">All topics</button>
                ${domains.map((d) => `<button type="button" class="u-tab ${state.exploreFilters.domain === d ? "active" : ""}" data-domain="${esc(d)}">${esc(d)}</button>`).join("")}
            </div>
            <div class="search-wrap">
                ${icon("search", 14)}
                <input id="discover-search" type="search" class="search-field" placeholder="Find a problem…  (/)" value="${esc(state.exploreFilters.q)}">
            </div>
        </section>

        ${problems.length ? `
        <section class="dossier-grid" aria-label="Visual briefings">
            ${problems.map((p) => {
                const estMin = estimateReadMin(Math.max(260, (p.statement || "").split(/\s+/).length * 8));
                const figs = p.visual_count || (p.is_featured ? 2 : 1);
                const matched = usePersonalized && prefSet.has(p.domain.toLowerCase());
                return `
                <article class="dossier-card">
                    <div class="dossier-card-meta">
                        <span class="cat-pill">${esc(p.domain)}</span>
                        <span>·</span>
                        <span>${estMin} min read</span>
                        ${matched ? `<span>·</span><span style="color:var(--accent-primary);font-weight:500;">For you</span>` : ""}
                    </div>
                    <h2 class="dossier-card-title"><a href="#/dossiers/${esc(p.slug)}">${esc(p.title)}</a></h2>
                    <p class="dossier-card-hook">${esc(p.statement)}</p>
                    <div class="dossier-card-foot">
                        <span>Includes ${figs} visual diagram${figs === 1 ? "" : "s"}</span>
                        <button type="button" class="save-icon-btn" data-save-slug="${esc(p.slug)}" data-save-title="${esc(p.title)}" aria-label="Save to bench" title="Save to bench">${icon("bookmark", 14)} Save</button>
                    </div>
                </article>`;
            }).join("")}
        </section>` : `<div class="empty-state"><span>No briefings matched that filter. Clear it to browse all rabbit holes.</span><button type="button" class="btn-secondary btn-sm" id="clear-exp-filter">Show all briefings</button></div>`}
    `);

    bindWelcomeActions(root, problems);
    root.querySelectorAll("[data-etab]").forEach((b) => b.addEventListener("click", () => {
        state.exploreTab = b.getAttribute("data-etab");
        renderExplore().catch((e) => showError(e.message));
    }));
    root.querySelector("#toggle-picked")?.addEventListener("click", () => {
        state.explorePersonalized = true;
        state.exploreFilters.domain = "";
        renderExplore().catch((e) => showError(e.message));
    });
    root.querySelectorAll("[data-domain]").forEach((b) => b.addEventListener("click", () => {
        const d = b.getAttribute("data-domain");
        state.exploreFilters.domain = d;
        if (!d) state.explorePersonalized = false;
        renderExplore().catch((e) => showError(e.message));
    }));
    root.querySelector("#clear-exp-filter")?.addEventListener("click", () => {
        state.exploreFilters = { domain: "", q: "" };
        renderExplore().catch((e) => showError(e.message));
    });
    document.getElementById("discover-search")?.addEventListener("input", debounce((e) => {
        state.exploreFilters.q = e.target.value.trim();
        renderExplore().catch((err) => showError(err.message));
    }, 180));
    root.querySelectorAll("[data-save-slug]").forEach((b) => b.addEventListener("click", () => {
        openSaveModal(b.getAttribute("data-save-slug"), b.getAttribute("data-save-title"));
    }));
}
