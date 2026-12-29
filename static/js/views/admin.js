/* Moderation & Administration View — Strictly role-gated. */

import { api } from "../api.js";
import { can, state } from "../state.js";
import { setView, toast } from "../components/ui.js";
import { esc, fmtDate, icon, statusClass } from "../utils.js";

export async function renderAdmin() {
    if (!can("moderate:queue")) {
        setView(`<div class="empty-state"><span>This room is just for moderators and maintainers.</span><a href="#/explore" class="btn-secondary">Back to Explore</a></div>`);
        return;
    }
    const tab = state.adminTab || "queue";
    const isAdmin = can("admin:users");
    const [queue, users, logs] = await Promise.all([
        api("/api/admin/queue"),
        isAdmin ? api("/api/admin/users") : Promise.resolve([]),
        can("admin:audit") ? api("/api/admin/audit-logs") : Promise.resolve([]),
    ]);

    const root = setView(`
        <section class="hero-compact" style="margin-bottom:18px;">
            <p class="eyebrow">Operations</p>
            <h1 class="h1">${icon("shield", 22)} Moderation &amp; Admin</h1>
        </section>

        <div class="lens-bar">
            <button type="button" class="lens-pill${tab === "queue" ? " active" : ""}" data-at="queue">Review Queue (${queue.investigations.length + queue.references.length + queue.quest_submissions.length + queue.reports.length})</button>
            ${isAdmin ? `<button type="button" class="lens-pill${tab === "users" ? " active" : ""}" data-at="users">Users &amp; Roles</button>` : ""}
            ${can("admin:audit") ? `<button type="button" class="lens-pill${tab === "audit" ? " active" : ""}" data-at="audit">Audit Logs</button>` : ""}
        </div>

        ${tab === "queue" ? `
            <h2 class="h2" style="font-size:18px;">Pending Investigations (${queue.investigations.length})</h2>
            ${queue.investigations.map((i) => `<div class="clean-card inline-row" style="justify-content:space-between;"><div><a href="#/investigations/${esc(i.slug)}" class="clean-card-title" style="color:var(--accent);">${esc(i.title)}</a><div class="ref-meta">by @${esc(i.author_username)} · ${esc(i.domain)}</div></div><a href="#/investigations/${esc(i.slug)}" class="btn-outline">Review →</a></div>`).join("") || `<p class="prose" style="font-size:13px;">None pending.</p>`}

            <h2 class="h2" style="font-size:18px;margin-top:20px;">Pending References (${queue.references.length})</h2>
            ${queue.references.map((r) => `<div class="clean-card inline-row" style="justify-content:space-between;"><div><div style="font-weight:600;font-size:13.5px;">${esc(r.title)}</div><div class="ref-meta">${esc(r.url)} · ${esc(r.problem_slug || "")}</div></div><div class="inline-row"><button class="btn-solid" data-ref-act="${r.id}:approve" style="height:28px;font-size:12px;">Approve</button><button class="btn-outline" data-ref-act="${r.id}:reject" style="height:28px;font-size:12px;">Reject</button></div></div>`).join("") || `<p class="prose" style="font-size:13px;">None pending.</p>`}

            <h2 class="h2" style="font-size:18px;margin-top:20px;">Quest Submissions (${queue.quest_submissions.length})</h2>
            ${queue.quest_submissions.map((q) => `<div class="clean-card inline-row" style="justify-content:space-between;"><div><div style="font-weight:600;font-size:13.5px;">${esc(q.quest_title)} — @${esc(q.username)}</div><div class="ref-meta">${esc(q.evidence_url)} ${esc(q.notes || "")}</div></div><div class="inline-row"><button class="btn-solid" data-q-act="${q.id}:approve" style="height:28px;font-size:12px;">Approve</button><button class="btn-outline" data-q-act="${q.id}:reject" style="height:28px;font-size:12px;">Reject</button></div></div>`).join("") || `<p class="prose" style="font-size:13px;">None pending.</p>`}

            <h2 class="h2" style="font-size:18px;margin-top:20px;">Open Reports (${queue.reports.length})</h2>
            ${queue.reports.map((rp) => `<div class="clean-card inline-row" style="justify-content:space-between;"><div><div style="font-weight:600;font-size:13.5px;">${esc(rp.reason)} (${esc(rp.target_type)}:${esc(rp.target_id)})</div><div class="ref-meta">${esc(rp.details || "")}</div></div><div class="inline-row"><button class="btn-solid" data-rep-act="${rp.id}:resolve" style="height:28px;font-size:12px;">Resolve</button><button class="btn-outline" data-rep-act="${rp.id}:dismiss" style="height:28px;font-size:12px;">Dismiss</button></div></div>`).join("") || `<p class="prose" style="font-size:13px;">No open reports.</p>`}
        ` : ""}

        ${tab === "users" && isAdmin ? `
            <div class="clean-card" style="overflow-x:auto;">
                <table class="data-table">
                    <thead><tr><th>User</th><th>Email</th><th>Role</th><th>Verified</th></tr></thead>
                    <tbody>${users.map((u) => `<tr><td>@${esc(u.username)}</td><td class="mono">${esc(u.email)}</td><td><select class="select" data-role-user="${u.id}" style="padding:4px 8px;font-size:12px;">${["member", "contributor", "moderator", "admin"].map((rl) => `<option value="${rl}"${u.role === rl ? " selected" : ""}>${rl}</option>`).join("")}</select></td><td><span class="status-pill ${statusClass(u.email_verified ? "verified" : "needs_review")}">${u.email_verified ? "yes" : "no"}</span></td></tr>`).join("")}</tbody>
                </table>
            </div>
        ` : ""}

        ${tab === "audit" ? `
            <div class="clean-card" style="overflow-x:auto;">
                <table class="data-table">
                    <thead><tr><th>When</th><th>Action</th><th>Target</th><th>Summary</th></tr></thead>
                    <tbody>${logs.map((l) => `<tr><td class="mono">${fmtDate(l.created_at)}</td><td class="mono">${esc(l.action)}</td><td class="mono">${esc(l.target_type)}:${esc(l.target_id)}</td><td>${esc(l.summary)}</td></tr>`).join("")}</tbody>
                </table>
            </div>
        ` : ""}
    `);

    root.querySelectorAll("[data-at]").forEach((b) => b.addEventListener("click", () => { state.adminTab = b.getAttribute("data-at"); renderAdmin(); }));
    root.querySelectorAll("[data-ref-act]").forEach((b) => b.addEventListener("click", async () => {
        const [id, dec] = b.getAttribute("data-ref-act").split(":");
        await api(`/api/admin/references/${id}/verify`, { method: "POST", body: JSON.stringify({ decision: dec, note: "" }) });
        toast(`Reference ${dec}d`);
        renderAdmin();
    }));
    root.querySelectorAll("[data-q-act]").forEach((b) => b.addEventListener("click", async () => {
        const [id, dec] = b.getAttribute("data-q-act").split(":");
        await api(`/api/admin/quests/submissions/${id}/review`, { method: "POST", body: JSON.stringify({ decision: dec, note: "" }) });
        toast(`Quest ${dec}d`);
        renderAdmin();
    }));
    root.querySelectorAll("[data-rep-act]").forEach((b) => b.addEventListener("click", async () => {
        const [id, dec] = b.getAttribute("data-rep-act").split(":");
        await api(`/api/admin/reports/${id}/resolve`, { method: "POST", body: JSON.stringify({ decision: dec, note: "" }) });
        toast(`Report ${dec}d`);
        renderAdmin();
    }));
    root.querySelectorAll("[data-role-user]").forEach((sel) => sel.addEventListener("change", async () => {
        try {
            await api(`/api/admin/users/${sel.getAttribute("data-role-user")}/role`, { method: "PATCH", body: JSON.stringify({ role: sel.value }) });
            toast("Role updated");
        } catch (err) { toast(err.message); renderAdmin(); }
    }));
}
