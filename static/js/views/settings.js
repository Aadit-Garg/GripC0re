/* Settings & BYOK AI Integrations View */

import { api } from "../api.js";
import { state } from "../state.js";
import { refreshAuth, setView, showError, toast } from "../components/ui.js";
import { csvToArr, esc, fmtDate, icon, linesToArr, statusClass } from "../utils.js";

export async function renderSettings() {
    if (!state.auth.authenticated) {
        window.location.hash = "#/login";
        return;
    }
    const tab = state.settingsTab || "byok";
    const [providers, creds, usage, sessions, outbox] = await Promise.all([
        api("/api/byok/providers"),
        api("/api/byok/credentials"),
        api("/api/byok/usage"),
        api("/api/auth/sessions"),
        state.meta && state.meta.dev_email_outbox ? api("/api/auth/dev-outbox").catch(() => []) : Promise.resolve([]),
    ]);

    const u = state.auth.user;
    const prof = state.auth.profile || {};

    const root = setView(`
        <section class="hero-compact" style="margin-bottom:18px;">
            <p class="eyebrow">Account</p>
            <h1 class="h1">Settings &amp; BYOK</h1>
        </section>

        <div class="lens-bar">
            <button type="button" class="lens-pill${tab === "byok" ? " active" : ""}" data-st="byok">${icon("spark", 13)} AI Integrations (BYOK)</button>
            <button type="button" class="lens-pill${tab === "profile" ? " active" : ""}" data-st="profile">${icon("user", 13)} Profile &amp; Account</button>
            <button type="button" class="lens-pill${tab === "sessions" ? " active" : ""}" data-st="sessions">${icon("shield", 13)} Sessions &amp; Security</button>
        </div>

        ${tab === "byok" ? `
        <div class="clean-card">
            <h2 class="h2" style="margin-top:0;">Bring Your Own Key (BYOK)</h2>
            <p class="prose" style="font-size:13.5px;margin-bottom:14px;">Keys are Fernet-encrypted at rest outside the database. Plaintext keys are never returned to the browser, logged, or stored in localStorage. Zero silent fallback to GripC0re keys.</p>
            <form id="byok-save-form" class="form-grid">
                <div class="field"><label>Provider</label><select name="provider" class="select">${Object.entries(providers).map(([k, v]) => `<option value="${esc(k)}">${esc(v.label || k)}</option>`).join("")}</select></div>
                <div class="field"><label>Preferred Model</label><input name="preferred_model" class="input" placeholder="e.g. gemini-2.5-flash" required></div>
                <div class="field full"><label>API Key (stored encrypted)</label><input name="api_key" type="password" class="input" autocomplete="off" placeholder="Paste provider API key…" required></div>
                <div class="field full"><button type="submit" class="btn-solid">Save encrypted key</button></div>
            </form>
        </div>

        <h3 class="clean-card-title" style="margin:20px 0 10px;">Connected Providers</h3>
        ${creds.length ? creds.map((c) => `
            <div class="clean-card inline-row" style="justify-content:space-between;">
                <div>
                    <div style="font-weight:600;font-size:14px;">${esc(c.provider)} <span class="mono" style="font-size:12px;color:var(--ink-3);">${esc(c.key_mask)}</span></div>
                    <div class="ref-meta">${esc(c.preferred_model)} · <span class="status-pill ${statusClass(c.status)}">${esc(c.status)}</span>${c.last_error ? ` · ${esc(c.last_error)}` : ""}</div>
                </div>
                <div class="inline-row">
                    <button type="button" class="btn-outline" data-val-prov="${esc(c.provider)}" style="height:30px;font-size:12px;">Validate</button>
                    <button type="button" class="btn-outline" data-del-prov="${esc(c.provider)}" style="height:30px;font-size:12px;color:var(--c-friction);">Remove</button>
                </div>
            </div>
        `).join("") : `<div class="clean-card"><p class="prose">No keys saved yet.</p></div>`}

        ${usage.length ? `
        <h3 class="clean-card-title" style="margin:20px 0 10px;">Recent BYOK Usage</h3>
        <div class="clean-card" style="overflow-x:auto;">
            <table class="data-table">
                <thead><tr><th>Provider</th><th>Model</th><th>Task</th><th>Tokens</th><th>Latency</th><th>Status</th></tr></thead>
                <tbody>${usage.map((r) => `<tr><td>${esc(r.provider)}</td><td class="mono">${esc(r.model)}</td><td>${esc(r.task_type)}</td><td class="mono">${r.input_tokens}/${r.output_tokens}</td><td class="mono">${r.latency_ms}ms</td><td><span class="status-pill ${statusClass(r.status)}">${esc(r.status)}</span></td></tr>`).join("")}</tbody>
            </table>
        </div>` : ""}` : ""}

        ${tab === "profile" ? `
        <div class="clean-card">
            <h2 class="h2" style="margin-top:0;">Public Profile</h2>
            <form id="prof-edit-form" class="form-grid">
                <div class="field"><label>Display Name</label><input name="display_name" class="input" value="${esc(prof.display_name || "")}"></div>
                <div class="field"><label>Expertise (comma)</label><input name="expertise" class="input" value="${esc((prof.expertise || []).join(", "))}"></div>
                <div class="field full"><label>Interests (comma)</label><input name="interests" class="input" value="${esc((prof.interests || []).join(", "))}"></div>
                <div class="field full"><label>Bio</label><textarea name="bio" class="textarea">${esc(prof.bio || "")}</textarea></div>
                <div class="field full"><label>Links (one https:// URL per line)</label><textarea name="links" class="textarea" style="min-height:60px;">${esc((prof.links || []).join("\n"))}</textarea></div>
                <div class="field full"><button type="submit" class="btn-solid">Save profile</button></div>
            </form>
        </div>

        <div class="clean-card" style="margin-top:16px;">
            <div class="inline-row" style="justify-content:space-between;">
                <div>
                    <div style="font-weight:600;font-size:14px;">Email Verification</div>
                    <div class="ref-meta">${esc(u.email)} · ${u.email_verified ? "Verified" : "Unverified"}</div>
                </div>
                ${!u.email_verified ? `<button type="button" class="btn-outline" id="resend-verify-btn">Resend verification</button>` : `<span class="status-pill ok">Verified</span>`}
            </div>
            ${outbox.length ? `<div style="margin-top:12px;border-top:1px solid var(--border);padding-top:10px;"><div class="aside-label">Dev Email Outbox</div>${outbox.slice(0, 4).map((m) => `<div class="ref-meta">${esc(m.subject)} → <a href="${esc(m.action_url)}" style="color:var(--c-bridge);">open link</a></div>`).join("")}</div>` : ""}
        </div>` : ""}

        ${tab === "sessions" ? `
        <div class="clean-card">
            <h2 class="h2" style="margin-top:0;">Active Sessions</h2>
            ${sessions.map((s) => `
                <div class="ref-row inline-row" style="justify-content:space-between;">
                    <div>
                        <div style="font-size:13px;font-weight:500;">${s.is_current ? "Current session" : "Session #" + s.id} ${s.revoked_at ? `<span class="status-pill bad">revoked</span>` : `<span class="status-pill ok">active</span>`}</div>
                        <div class="ref-meta">${esc(s.ip_address || "local")} · ${esc((s.user_agent || "").slice(0, 64))} · ${fmtDate(s.created_at)}</div>
                    </div>
                    ${!s.revoked_at && !s.is_current ? `<button type="button" class="btn-outline" data-rev-sess="${s.id}" style="height:28px;font-size:11.5px;">Revoke</button>` : ""}
                </div>
            `).join("")}
        </div>
        <div class="clean-card" style="margin-top:16px;border-color:var(--c-friction-soft);">
            <h3 class="clean-card-title" style="color:var(--c-friction);">Danger Zone</h3>
            <p class="prose" style="font-size:13px;margin:6px 0 12px;">Deleting your account deactivates login and purges all stored BYOK keys permanently.</p>
            <button type="button" class="btn-outline" id="del-account-btn" style="color:var(--c-friction);">Delete my account</button>
        </div>` : ""}
    `);

    root.querySelectorAll("[data-st]").forEach((b) => b.addEventListener("click", () => {
        state.settingsTab = b.getAttribute("data-st");
        renderSettings();
    }));

    root.querySelector("#byok-save-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
            await api("/api/byok/credentials", {
                method: "POST",
                body: JSON.stringify({ provider: fd.get("provider"), preferred_model: fd.get("preferred_model"), api_key: fd.get("api_key") }),
            });
            toast("API key saved & encrypted");
            renderSettings();
        } catch (err) { showError(err.message); }
    });
    root.querySelectorAll("[data-val-prov]").forEach((b) => b.addEventListener("click", async () => {
        const prov = b.getAttribute("data-val-prov");
        b.disabled = true;
        b.textContent = "Checking…";
        try {
            const r = await api(`/api/byok/credentials/${encodeURIComponent(prov)}/validate`, { method: "POST" });
            toast(`${prov}: ${r.status}`);
            renderSettings();
        } catch (err) { toast(err.message); b.disabled = false; b.textContent = "Validate"; }
    }));
    root.querySelectorAll("[data-del-prov]").forEach((b) => b.addEventListener("click", async () => {
        await api(`/api/byok/credentials/${encodeURIComponent(b.getAttribute("data-del-prov"))}`, { method: "DELETE" });
        toast("API key removed");
        renderSettings();
    }));

    root.querySelector("#prof-edit-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
            await api("/api/profiles/me", {
                method: "PATCH",
                body: JSON.stringify({
                    display_name: fd.get("display_name"),
                    bio: fd.get("bio"),
                    expertise: csvToArr(fd.get("expertise")),
                    interests: csvToArr(fd.get("interests")),
                    links: linesToArr(fd.get("links")),
                }),
            });
            await refreshAuth();
            toast("Profile updated");
        } catch (err) { showError(err.message); }
    });

    root.querySelector("#resend-verify-btn")?.addEventListener("click", async () => {
        const r = await api("/api/auth/resend-verification", { method: "POST" });
        toast(r.dev_verify_token ? "Verification link added to Dev Outbox below" : "Verification email sent");
        renderSettings();
    });

    root.querySelectorAll("[data-rev-sess]").forEach((b) => b.addEventListener("click", async () => {
        await api(`/api/auth/sessions/${b.getAttribute("data-rev-sess")}`, { method: "DELETE" });
        toast("Session revoked");
        renderSettings();
    }));

    root.querySelector("#del-account-btn")?.addEventListener("click", async () => {
        if (!window.confirm("Permanently deactivate your account and purge all BYOK keys?")) return;
        await api("/api/auth/account", { method: "DELETE" });
        await refreshAuth();
        toast("Account deleted");
        window.location.hash = "#/explore";
    });
}
