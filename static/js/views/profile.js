/* Public & Own Profile View */

import { api } from "../api.js";
import { state } from "../state.js";
import { setView } from "../components/ui.js";
import { esc, fmtDate, icon, safeUrl } from "../utils.js";

export async function renderProfile(username) {
    const p = await api(`/api/profiles/${encodeURIComponent(username)}`);
    const isMe = state.auth.authenticated && state.auth.user.username === p.username;
    const lvl = p.level || { level: 1, title: "Observer", xp_total: 0, progress_pct: 0 };

    setView(`
        <div class="profile-head">
            <div class="profile-avatar">${esc(p.username.slice(0, 1))}</div>
            <div style="flex:1;min-width:220px;">
                <div class="inline-row">
                    <h1 class="h1" style="margin:0;font-size:28px;">${esc(p.display_name || p.username)}</h1>
                    <span class="status-pill">${esc(p.role)}</span>
                    ${p.email_verified ? `<span class="status-pill ok">verified</span>` : ""}
                </div>
                <div class="mono" style="font-size:12px;color:var(--ink-3);margin:4px 0 8px;">@${esc(p.username)} · Joined ${fmtDate(p.joined_at)} · ${p.streak_days}d streak</div>
                ${p.bio ? `<p class="prose" style="font-size:14.5px;max-width:620px;">${esc(p.bio)}</p>` : ""}
                <div class="inline-row" style="margin-top:8px;">
                    ${(p.expertise || []).map((x) => `<span class="sig-tag sig-tag-bridge">${esc(x)}</span>`).join("")}
                    ${(p.interests || []).map((x) => `<span class="sig-tag sig-tag-deep_dive">${esc(x)}</span>`).join("")}
                </div>
                ${(p.links || []).length ? `<div class="inline-row" style="margin-top:8px;">${p.links.filter(safeUrl).map((l) => `<a href="${esc(safeUrl(l))}" target="_blank" rel="noopener noreferrer" class="mono" style="font-size:11.5px;color:var(--c-bridge);">${esc(l)} ${icon("external", 11)}</a>`).join("")}</div>` : ""}
            </div>
            <div class="inline-row">
                ${isMe ? `<a href="#/settings" class="btn-outline">${icon("settings", 14)} Edit profile &amp; keys</a>` : ""}
            </div>
        </div>

        <div class="clean-card" style="margin-top:20px;">
            <div class="inline-row" style="justify-content:space-between;">
                <span style="font-weight:600;font-size:14px;">Level ${lvl.level} — ${esc(lvl.title)}</span>
                <span class="mono" style="font-size:12px;color:var(--ink-3);">${lvl.xp_total} XP · ${p.gp_balance} GP</span>
            </div>
            <div class="xp-bar"><div class="xp-fill" style="width:${lvl.progress_pct || 0}%"></div></div>
        </div>

        <div class="stats-row" style="margin-top:16px;">
            <div class="stat-box"><div class="stat-val">${p.stats.approved_investigations}</div><div class="stat-lbl">Investigations</div></div>
            <div class="stat-box"><div class="stat-val">${p.stats.verified_references}</div><div class="stat-lbl">Verified refs</div></div>
            <div class="stat-box"><div class="stat-val">${p.stats.reviews_completed}</div><div class="stat-lbl">Reviews</div></div>
            <div class="stat-box"><div class="stat-val">${p.stats.achievements_unlocked}</div><div class="stat-lbl">Badges</div></div>
        </div>

        ${p.achievements.length ? `
        <h2 class="h2" style="margin-top:24px;">Achievements</h2>
        <div class="ach-grid">
            ${p.achievements.map((a) => `<div class="ach-card"><div style="font-weight:600;font-size:14px;">${icon("trophy", 14)} ${esc(a.title)}</div><p class="prose" style="font-size:12.5px;margin-top:4px;">${esc(a.description)}</p></div>`).join("")}
        </div>` : ""}

        <h2 class="h2" style="margin-top:24px;">Approved Investigations</h2>
        ${p.investigations.length ? `<div class="problem-grid">${p.investigations.map((i) => `
            <a href="#/investigations/${esc(i.slug)}" class="p-card" style="text-decoration:none;">
                <span class="mono" style="font-size:10.5px;color:var(--ink-3);text-transform:uppercase;">${esc(i.domain)}</span>
                <h3 class="p-card-title">${esc(i.title)}</h3>
                <div class="p-card-foot"><span>${esc(i.status)}</span><span>${fmtDate(i.created_at)}</span></div>
            </a>
        `).join("")}</div>` : `<div class="clean-card"><p class="prose">No approved investigations yet.</p></div>`}
    `);
}
