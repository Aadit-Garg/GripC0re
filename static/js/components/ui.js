/* GripC0re Shared UI Components — telemetry header, popover menu, modal, slide-over drawer, blueprint figure plates. */

import { api } from "../api.js";
import { applyMotion, applyTheme, can, state } from "../state.js";
import { celebrateBurst, enhanceView } from "../motion.js";
import { downloadSvgMarkup, esc, icon } from "../utils.js";

let pendingDir = "depth";
export function setTransitionDirection(dir) { pendingDir = dir; }

export function setView(html) {
    const root = document.getElementById("view-root");
    root.classList.remove("is-leaving-forward", "is-leaving-back");
    const cls = pendingDir === "forward" ? "dir-forward" : pendingDir === "back" ? "dir-back" : "dir-depth";
    root.innerHTML = `<div class="view-enter ${cls}">${html}</div>`;
    enhanceView(root);
    return root;
}

export function showError(msg) {
    document.getElementById("global-error-text").textContent = msg;
    document.getElementById("global-error").hidden = false;
}
export function clearError() { document.getElementById("global-error").hidden = true; }

let toastTimer = null;
export function toast(msg, celebrate = false) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.toggle("celebrate", celebrate);
    el.hidden = false;
    if (celebrate) celebrateBurst(document.getElementById("gp-balance-pill") || el);
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, celebrate ? 2800 : 2200);
}

export function openModal(title, html, wide = false) {
    const dlg = document.getElementById("modal-dialog");
    if (dlg) dlg.classList.toggle("modal-wide", wide);
    document.getElementById("modal-title").textContent = title;
    document.getElementById("modal-body").innerHTML = html;
    document.getElementById("modal-backdrop").hidden = false;
}
export function closeModal() {
    document.getElementById("modal-backdrop").hidden = true;
    document.getElementById("modal-dialog")?.classList.remove("modal-wide");
}

export function openDrawer(title, html) {
    document.getElementById("drawer-title").textContent = title;
    document.getElementById("drawer-body").innerHTML = html;
    document.getElementById("drawer-backdrop").hidden = false;
}
export function closeDrawer() {
    const el = document.getElementById("drawer-backdrop");
    if (el) el.hidden = true;
}

export function openEpistemicModal() {
    const list = (state.meta && state.meta.epistemic_statuses) || [];
    openModal("Epistemic Standards", `
        <p class="prose" style="font-size:13.5px;">GripC0re separates verified engineering facts from hypotheses and AI-assisted suggestions.</p>
        <div>${list.map((s) => `<div class="hairline-row" style="padding:10px 0;"><div style="font-weight:600;font-size:13px;">${esc(s.label)}</div><div style="font-size:12.5px;color:var(--ink-secondary);margin-top:2px;">${esc(s.description)}</div></div>`).join("")}</div>
    `);
}

export async function refreshMeta() {
    state.meta = await api("/api/meta");
}

export async function refreshAuth() {
    state.auth = await api("/api/auth/me");
    renderAuthArea();
}

export function requireAuthPrompt(message = "Create a quick account so your saved rabbit holes, diagrams, and bench notes stay waiting for you.") {
    openModal("Save your spot on the bench", `
        <p class="prose" style="font-size:14px;">${esc(message)}</p>
        <div class="inline-row">
            <a href="#/register" class="btn-primary btn-accent" id="modal-go-reg" style="flex:1;">Create free account</a>
            <a href="#/login" class="btn-secondary" id="modal-go-login" style="flex:1;">I already have one</a>
        </div>
    `);
    document.getElementById("modal-go-login")?.addEventListener("click", closeModal);
    document.getElementById("modal-go-reg")?.addEventListener("click", closeModal);
}

export function renderAuthArea() {
    const el = document.getElementById("auth-area");
    if (!el) return;
    if (!state.auth.authenticated) {
        el.innerHTML = `
            <a href="#/login" class="btn-ghost btn-sm">Sign in</a>
            <a href="#/register" class="btn-primary btn-sm">Get Started</a>
        `;
        return;
    }
    const u = state.auth.user;
    const lvl = state.auth.level || { level: 1, title: "Observer", xp_total: 0 };
    const lvlPad = String(lvl.level).padStart(2, "0");
    const isMod = can("moderate:queue");
    const curTheme = document.documentElement.getAttribute("data-theme") || "paper";
    const curMotion = document.documentElement.getAttribute("data-motion") || "full";

    el.innerHTML = `
        <a href="#/profile/${esc(u.username)}" class="xp-mini-pill" title="Level ${lvl.level} ${esc(lvl.title)} · ${lvl.xp_total} XP · View ledger">
            <span>LVL ${lvlPad}</span>
            <span>·</span>
            <strong>${state.auth.gp_balance} GP</strong>
        </a>
        <button type="button" class="user-chip" id="user-menu-btn" aria-expanded="false" aria-haspopup="menu">
            <span class="avatar-dot">${esc(u.username.slice(0, 1))}</span>
            <span>${esc(u.username)}</span>
        </button>
        <div class="user-menu" id="user-menu" role="menu" hidden>
            <div class="menu-summary">
                <div style="font-weight:600;font-size:13px;">@${esc(u.username)}</div>
                <div class="mono" style="font-size:11px;color:var(--ink-muted);">LVL ${lvlPad} · ${lvl.xp_total} XP · ${state.auth.gp_balance} GP</div>
                ${!u.email_verified ? `<div style="margin-top:6px;"><a href="#/settings" class="status-pill warn">Verify email →</a></div>` : ""}
            </div>
            <a href="#/profile/${esc(u.username)}" class="menu-item" role="menuitem"><span>${icon("user", 14)} Profile</span></a>
            <a href="#/settings" class="menu-item" role="menuitem"><span>${icon("settings", 14)} Settings &amp; BYOK</span></a>
            <div class="menu-sep"></div>
            <button type="button" class="menu-item" id="menu-theme-btn"><span>${icon(curTheme === "paper" ? "moon" : "sun", 14)} Theme</span><span class="mono" style="font-size:10.5px;color:var(--ink-muted);">${curTheme === "paper" ? "Paper" : "Dark"}</span></button>
            <button type="button" class="menu-item" id="menu-motion-btn"><span>${icon("activity", 14)} Motion</span><span class="mono" style="font-size:10.5px;color:var(--ink-muted);">${curMotion === "full" ? "On" : "Reduced"}</span></button>
            ${isMod ? `<div class="menu-sep"></div><a href="#/admin" class="menu-item" role="menuitem"><span>${icon("shield", 14)} Moderation</span></a>` : ""}
            <div class="menu-sep"></div>
            <button type="button" class="menu-item danger" id="logout-btn" role="menuitem"><span>${icon("logout", 14)} Sign out</span></button>
        </div>
    `;

    const btn = document.getElementById("user-menu-btn");
    const menu = document.getElementById("user-menu");
    btn.addEventListener("click", (e) => {
        e.stopPropagation();
        menu.hidden = !menu.hidden;
        btn.setAttribute("aria-expanded", String(!menu.hidden));
    });
    document.getElementById("menu-theme-btn").addEventListener("click", () => {
        applyTheme(document.documentElement.getAttribute("data-theme") === "paper" ? "dark" : "paper");
        renderAuthArea();
    });
    document.getElementById("menu-motion-btn").addEventListener("click", () => {
        const next = document.documentElement.getAttribute("data-motion") === "full" ? "reduced" : "full";
        applyMotion(next);
        renderAuthArea();
    });
    document.getElementById("logout-btn").addEventListener("click", async () => {
        await api("/api/auth/logout", { method: "POST" });
        await refreshAuth();
        toast("Signed out");
        window.location.hash = "#/explore";
    });
}

export async function openSaveModal(slug, title) {
    if (!state.auth.authenticated) {
        return requireAuthPrompt("Sign in to save dossiers and signals into your Bench Trays.");
    }
    const trays = await api("/api/trays");
    const mine = trays.filter((t) => t.user_id === state.auth.user.id);
    const opts = mine.map((t) => `<option value="${t.id}">${esc(t.name)} (${t.items.length})</option>`).join("");
    openModal("Save to Bench Tray", `
        <div style="font-weight:600;font-size:15px;line-height:1.35;">${esc(title)}</div>
        ${mine.length ? `
        <form id="m-save-form" class="field" style="gap:10px;">
            <select id="m-tray-id" class="select">${opts}</select>
            <textarea id="m-tray-note" class="textarea" style="min-height:66px;" placeholder="Add a quick bench note…"></textarea>
            <button type="submit" class="btn-primary" style="width:100%;">Save to tray</button>
        </form>` : ""}
        <form id="m-new-tray" class="inline-row" style="padding-top:12px;border-top:1px solid var(--border-hairline);flex-wrap:nowrap;">
            <input id="m-new-name" class="input" placeholder="Or create a new tray…" required>
            <button type="submit" class="btn-secondary">Create</button>
        </form>
    `);
    document.getElementById("m-save-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
            await api(`/api/trays/${document.getElementById("m-tray-id").value}/items`, {
                method: "POST",
                body: JSON.stringify({ problem_slug: slug, note: document.getElementById("m-tray-note").value }),
            });
            closeModal();
            toast("Saved to bench tray");
        } catch (err) { toast(err.message); }
    });
    document.getElementById("m-new-tray").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
            const tr = await api("/api/trays", {
                method: "POST",
                body: JSON.stringify({ name: document.getElementById("m-new-name").value.trim(), description: "" }),
            });
            await api(`/api/trays/${tr.id}/items`, {
                method: "POST",
                body: JSON.stringify({ problem_slug: slug, note: "" }),
            });
            closeModal();
            toast(`Saved to ${tr.name}`);
        } catch (err) { toast(err.message); }
    });
}

export function openReportModal(targetType, targetId) {
    if (!state.auth.authenticated) return requireAuthPrompt("Sign in to report issues.");
    openModal("Report Content", `
        <form id="rep-form" class="field" style="gap:10px;">
            <label>Reason</label>
            <input name="reason" class="input" placeholder="Broken link, inaccurate claim, spam…" required>
            <label>Details</label>
            <textarea name="details" class="textarea"></textarea>
            <button type="submit" class="btn-primary">Submit report</button>
        </form>
    `);
    document.getElementById("rep-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
            await api("/api/reports", {
                method: "POST",
                body: JSON.stringify({ target_type: targetType, target_id: String(targetId), reason: fd.get("reason"), details: fd.get("details") || "" }),
            });
            closeModal();
            toast("Report submitted to moderators");
        } catch (err) { toast(err.message); }
    });
}

export function renderGfxFigure(visual, idx = 1) {
    const caption = (visual.spec_json && (visual.spec_json.caption || visual.spec_json.description)) || "";
    const title = (visual.spec_json && visual.spec_json.title) || "Diagram";
    const slug = title.toLowerCase().replace(/[^a-z0-9]+/g, "-");
    const figNum = String(idx).padStart(2, "0");
    return `
        <figure class="dossier-figure" data-gfx-id="${visual.id || ""}">
            <div class="dossier-figure-plate">${visual.svg}</div>
            <figcaption class="gfx-meta-bar">
                <span><span class="fig-index">Fig ${figNum}</span><strong style="color:var(--ink-primary);font-weight:500;">${esc(title)}</strong>${caption ? ` — How to read this: ${esc(caption)}` : ""}</span>
                <span class="inline-row" style="gap:4px;">
                    <button type="button" class="btn-ghost btn-sm" data-zoom-title="${esc(`Fig ${figNum} — ${title}`)}">${icon("maximize", 13)} Zoom</button>
                    <button type="button" class="btn-ghost btn-sm" data-dl-name="${esc(slug)}">${icon("download", 13)} Download .svg</button>
                </span>
            </figcaption>
        </figure>
    `;
}

export function bindSvgDownloads(root) {
    root.querySelectorAll("[data-dl-name]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const fig = btn.closest(".dossier-figure, .gfx-figure");
            const svg = fig && fig.querySelector("svg");
            if (svg) downloadSvgMarkup(svg.outerHTML, `${btn.getAttribute("data-dl-name")}.svg`);
        });
    });
    root.querySelectorAll("[data-zoom-title]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const fig = btn.closest(".dossier-figure, .gfx-figure");
            const svg = fig && fig.querySelector("svg");
            if (!svg) return;
            openModal(btn.getAttribute("data-zoom-title"), `<div class="dossier-figure-plate" style="border-radius:var(--radius-md);">${svg.outerHTML}</div>`, true);
        });
    });
}
