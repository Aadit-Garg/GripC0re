/* Challenges: Weekend Quests | Reward Marketplace | Leaderboard | Achievements & Immutable Ledger */

import { api } from "../api.js";
import { state } from "../state.js";
import { closeModal, openModal, refreshAuth, requireAuthPrompt, setView, showError, toast } from "../components/ui.js";
import { esc, fmtDate, icon, randomKey, statusClass } from "../utils.js";

export async function renderChallenges() {
    const [ov, quests, catalog, board] = await Promise.all([
        api("/api/rewards/overview"),
        api("/api/quests"),
        api("/api/rewards/catalog"),
        api("/api/leaderboard"),
    ]);
    const lvl = ov.level;
    const tab = state.challengeTab;

    const root = setView(`
        <section class="masthead">
            <div>
                <h1 class="masthead-title">Weekend challenges</h1>
                <p class="masthead-desc">Small, hands-on tasks to verify claims, poke at real hardware, and earn recognition along the way.</p>
            </div>
        </section>

        ${ov.authenticated ? `
        <section class="xp-banner">
            <div>
                <div class="inline-row"><strong style="font-size:16px;">Level ${lvl.level} — ${esc(lvl.title)}</strong><span class="mono" style="font-size:12px;color:var(--ink-3);">${lvl.xp_total}${lvl.next_level_xp ? ` / ${lvl.next_level_xp}` : ""} XP</span></div>
                <div class="xp-track"><div class="xp-fill" style="width:${lvl.progress_pct}%"></div></div>
            </div>
            <div class="gp-pill" id="gp-balance-pill">${ov.gp_balance} GP</div>
        </section>` : ""}

        <div class="lens-bar" role="tablist">
            ${[["quests", "Quests", "trophy"], ["rewards", "Marketplace", "bookmark"], ["leaderboard", "Leaderboard", "activity"], ["ledger", "Ledger & Badges", "shield"]].map(([id, label, ic]) => `
                <button type="button" class="lens-btn ${tab === id ? "active" : ""}" data-qtab="${id}">${icon(ic, 14)}<span>${label}</span></button>
            `).join("")}
        </div>

        ${tab === "quests" ? `
        <div class="cards-grid">
            ${quests.map((q) => `
                <article class="p-card">
                    <div class="card-top"><span class="domain-chip">${esc(q.domain)} · ${esc(q.difficulty)}</span>${q.is_seasonal ? `<span class="status-pill purple">${esc(q.deadline_label || "Seasonal")}</span>` : ""}</div>
                    <h2 class="p-card-title">${esc(q.title)}</h2>
                    <p class="p-card-excerpt" style="-webkit-line-clamp:4;">${esc(q.description)}</p>
                    <div class="mono" style="font-size:11.5px;color:var(--ink-3);"><strong>Verification:</strong> ${esc(q.verification_condition)}</div>
                    <div class="card-foot">
                        <span class="mono" style="color:var(--c-bridge);">+${q.xp_reward} XP</span>
                        <span class="mono" style="color:var(--accent);">+${q.gp_reward} GP</span>
                        <span class="spacer"></span>
                        ${q.my_status ? `<span class="status-pill ${statusClass(q.my_status)}">${esc(q.my_status)}</span>` : `<button type="button" class="btn-outline" style="height:30px;font-size:12px;" data-quest-sub="${esc(q.slug)}" data-quest-title="${esc(q.title)}">Submit proof</button>`}
                    </div>
                </article>
            `).join("")}
        </div>` : ""}

        ${tab === "rewards" ? `
        <div class="cards-grid">
            ${catalog.map((r) => `
                <article class="p-card">
                    <div class="card-top"><span class="domain-chip">${esc(r.category)}</span><span class="mono" style="font-size:11px;color:var(--ink-3);">${r.stock == null ? "unlimited" : `${r.stock} left`}</span></div>
                    <h2 class="p-card-title">${esc(r.title)}</h2>
                    <p class="p-card-excerpt">${esc(r.description)}</p>
                    <div class="card-foot">
                        <span class="mono" style="font-weight:600;color:var(--accent);">${r.gp_cost} GP</span>
                        <span class="spacer"></span>
                        <button type="button" class="btn-solid" style="height:30px;font-size:12px;" data-redeem="${esc(r.slug)}">Redeem</button>
                    </div>
                </article>
            `).join("")}
        </div>` : ""}

        ${tab === "leaderboard" ? `
        <div class="form-card" style="padding:12px 18px;">
            ${board.length ? `<table class="data-table"><thead><tr><th>#</th><th>Engineer</th><th>Level</th><th>XP</th></tr></thead><tbody>
                ${board.map((b) => `<tr><td class="mono">${b.rank}</td><td><a href="#/profile/${esc(b.username)}" style="font-weight:500;">@${esc(b.username)}</a></td><td class="mono" style="font-size:12px;color:var(--ink-3);">Lv ${b.level} ${esc(b.level_title)}</td><td class="mono">${b.xp}</td></tr>`).join("")}
            </tbody></table>` : `<div class="state-box">Leaderboard fills as contributors earn verified XP.</div>`}
        </div>` : ""}

        ${tab === "ledger" ? `
        <p class="aside-label">Achievements</p>
        <div class="ach-grid" style="margin-bottom:26px;">
            ${ov.achievements.map((a) => `
                <div class="ach-card ${a.unlocked ? "unlocked" : ""}">
                    <div style="font-weight:600;font-size:14px;">${esc(a.title)}</div>
                    <p class="prose" style="font-size:12.5px;margin-top:4px;">${esc(a.description)}</p>
                    <div class="mono" style="font-size:11px;color:var(--ink-3);margin-top:6px;">+${a.xp_bonus} XP · +${a.gp_bonus} GP</div>
                </div>
            `).join("")}
        </div>
        ${ov.authenticated ? `
        <p class="aside-label">Immutable XP &amp; GP Ledger</p>
        <div class="form-card" style="padding:12px 18px;">
            ${(ov.xp_history.length || ov.gp_history.length) ? `<table class="data-table"><thead><tr><th>Type</th><th>Delta</th><th>Reason</th><th>Date</th></tr></thead><tbody>
                ${ov.xp_history.map((x) => `<tr><td class="mono">XP</td><td class="mono" style="color:var(--c-bridge);">+${x.amount}</td><td>${esc(x.reason)}</td><td class="mono" style="font-size:11px;">${fmtDate(x.created_at)}</td></tr>`).join("")}
                ${ov.gp_history.map((g) => `<tr><td class="mono">GP</td><td class="mono" style="color:${g.amount >= 0 ? "var(--accent)" : "var(--c-friction)"};">${g.amount >= 0 ? "+" : ""}${g.amount}</td><td>${esc(g.reason)}</td><td class="mono" style="font-size:11px;">${fmtDate(g.created_at)}</td></tr>`).join("")}
            </tbody></table>` : `<div class="state-box">No ledger transactions yet.</div>`}
        </div>` : `<div class="state-box"><a href="#/login" style="color:var(--accent);">Sign in</a> to view your personal ledger.</div>`}` : ""}
    `);

    root.querySelectorAll("[data-qtab]").forEach((b) => b.addEventListener("click", () => {
        state.challengeTab = b.getAttribute("data-qtab");
        renderChallenges();
    }));
    root.querySelectorAll("[data-quest-sub]").forEach((b) => b.addEventListener("click", () => {
        if (!state.auth.authenticated) return requireAuthPrompt("Sign in to submit quest evidence.");
        const slug = b.getAttribute("data-quest-sub");
        openModal("Submit Quest Evidence", `
            <div style="font-weight:600;font-size:15px;">${esc(b.getAttribute("data-quest-title"))}</div>
            <form id="q-sub-form" class="field" style="gap:10px;">
                <label>Evidence URL (repo, gist, investigation)</label>
                <input name="url" type="url" class="input" placeholder="https://..." required>
                <label>Summary notes</label>
                <textarea name="notes" class="textarea"></textarea>
                <button type="submit" class="btn-solid">Submit for verification</button>
            </form>
        `);
        document.getElementById("q-sub-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            const fd = new FormData(e.target);
            try {
                await api(`/api/quests/${encodeURIComponent(slug)}/submit`, { method: "POST", body: JSON.stringify({ evidence_url: fd.get("url"), notes: fd.get("notes") || "" }) });
                closeModal();
                toast("Quest evidence submitted");
                renderChallenges();
            } catch (err) { toast(err.message); }
        });
    }));
    root.querySelectorAll("[data-redeem]").forEach((b) => b.addEventListener("click", async () => {
        if (!state.auth.authenticated) return requireAuthPrompt("Sign in to redeem GP rewards.");
        try {
            const res = await api(`/api/rewards/${encodeURIComponent(b.getAttribute("data-redeem"))}/redeem`, {
                method: "POST",
                body: JSON.stringify({ idempotency_key: randomKey() }),
            });
            await refreshAuth();
            toast(`Reward redeemed! (-${res.gp_spent} GP)`, true);
            renderChallenges();
        } catch (err) { showError(err.message); }
    }));
}
