/* Auth Views — Login, Register, Forgot Password, Verify Email / Reset Password */

import { api } from "../api.js";
import { state } from "../state.js";
import { refreshAuth, setView, toast } from "../components/ui.js";
import { esc } from "../utils.js";

function oauthNotice() {
    const o = (state.meta && state.meta.oauth_providers) || {};
    return `
        <div class="inline-row" style="margin-top:12px;">
            <button type="button" class="btn-outline" style="flex:1;opacity:${o.google ? 1 : 0.55};" ${o.google ? "" : "disabled"} title="${o.google ? "" : "Google OAuth credentials not configured"}">Google</button>
            <button type="button" class="btn-outline" style="flex:1;opacity:${o.github ? 1 : 0.55};" ${o.github ? "" : "disabled"} title="${o.github ? "" : "GitHub OAuth credentials not configured"}">GitHub</button>
        </div>
    `;
}

export function renderLogin() {
    setView(`
        <div class="auth-card">
            <h1 class="h1" style="font-size:26px;margin-bottom:6px;">Welcome back</h1>
            <p class="prose" style="font-size:13.5px;margin-bottom:18px;">Sign in to access your Workbench, Bench Trays, and BYOK keys.</p>
            <form id="login-form" class="field" style="gap:12px;">
                <div class="field"><label>Email or Username</label><input name="ident" class="input" required autocomplete="username"></div>
                <div class="field"><label>Password</label><input name="password" type="password" class="input" required autocomplete="current-password"></div>
                <div id="auth-err" class="alert-bar" style="margin:0;" hidden></div>
                <button type="submit" class="btn-solid" style="width:100%;">Sign in</button>
            </form>
            ${oauthNotice()}
            <div class="inline-row" style="justify-content:space-between;margin-top:16px;font-size:12.5px;">
                <a href="#/forgot-password" style="color:var(--ink-2);">Forgot password?</a>
                <a href="#/register" style="color:var(--accent);font-weight:500;">Create account →</a>
            </div>
        </div>
    `);
    document.getElementById("login-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const errEl = document.getElementById("auth-err");
        try {
            await api("/api/auth/login", { method: "POST", body: JSON.stringify({ email_or_username: fd.get("ident"), password: fd.get("password") }) });
            await refreshAuth();
            toast("Signed in");
            window.location.hash = "#/explore";
        } catch (err) {
            errEl.textContent = err.message;
            errEl.hidden = false;
        }
    });
}

export function renderRegister() {
    setView(`
        <div class="auth-card">
            <h1 class="h1" style="font-size:26px;margin-bottom:6px;">Save your spot on the bench</h1>
            <p class="prose" style="font-size:13.5px;margin-bottom:18px;">Create a free account so your saved rabbit holes, diagrams, and bench notes stay waiting for you.</p>
            <form id="reg-form" class="field" style="gap:12px;">
                <div class="field"><label>Username</label><input name="username" class="input" required minlength="3" maxlength="32" autocomplete="username"></div>
                <div class="field"><label>Email</label><input name="email" type="email" class="input" required autocomplete="email"></div>
                <div class="field"><label>Password (min 8 chars)</label><input name="password" type="password" class="input" required minlength="8" autocomplete="new-password"></div>
                <div id="auth-err" class="alert-bar" style="margin:0;" hidden></div>
                <button type="submit" class="btn-solid" style="width:100%;">Create account</button>
            </form>
            ${oauthNotice()}
            <div style="margin-top:16px;font-size:12.5px;text-align:center;">
                Already have an account? <a href="#/login" style="color:var(--accent);font-weight:500;">Sign in</a>
            </div>
        </div>
    `);
    document.getElementById("reg-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const errEl = document.getElementById("auth-err");
        try {
            await api("/api/auth/register", { method: "POST", body: JSON.stringify({ username: fd.get("username"), email: fd.get("email"), password: fd.get("password") }) });
            await refreshAuth();
            toast("Account created — welcome to GripC0re", true);
            window.location.hash = "#/explore";
        } catch (err) {
            errEl.textContent = err.message;
            errEl.hidden = false;
        }
    });
}

export function renderForgot() {
    setView(`
        <div class="auth-card">
            <h1 class="h1" style="font-size:24px;margin-bottom:6px;">Reset password</h1>
            <p class="prose" style="font-size:13.5px;margin-bottom:16px;">Enter your email to generate a reset link.</p>
            <form id="forgot-form" class="field" style="gap:12px;">
                <input name="email" type="email" class="input" required placeholder="you@example.com">
                <button type="submit" class="btn-solid" style="width:100%;">Send reset link</button>
            </form>
            <div id="forgot-out" style="margin-top:14px;"></div>
        </div>
    `);
    document.getElementById("forgot-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const res = await api("/api/auth/forgot-password", { method: "POST", body: JSON.stringify({ email: fd.get("email") }) });
        document.getElementById("forgot-out").innerHTML = res.dev_reset_token
            ? `<div class="callout"><p class="prose" style="font-size:12.5px;">Dev mode reset link:</p><a href="#/reset-password?token=${esc(res.dev_reset_token)}" style="color:var(--c-bridge);font-size:13px;">Open reset page →</a></div>`
            : `<p class="prose" style="font-size:13px;">If that account exists, a reset email has been queued.</p>`;
    });
}

export function renderTokenAction(purpose, token) {
    if (purpose === "verify") {
        setView(`<div class="auth-card"><h1 class="h1" style="font-size:24px;">Verifying email…</h1><div id="tok-out" class="prose">Checking token…</div></div>`);
        api("/api/auth/verify-email", { method: "POST", body: JSON.stringify({ token }) })
            .then(async () => {
                await refreshAuth();
                document.getElementById("tok-out").innerHTML = `Email verified! <a href="#/explore" style="color:var(--accent);">Continue to Explore →</a>`;
            })
            .catch((err) => { document.getElementById("tok-out").innerHTML = `<div class="alert-bar">${esc(err.message)}</div>`; });
        return;
    }

    setView(`
        <div class="auth-card">
            <h1 class="h1" style="font-size:24px;margin-bottom:8px;">Choose a new password</h1>
            <form id="reset-form" class="field" style="gap:12px;">
                <input name="new_password" type="password" class="input" required minlength="8" placeholder="New password (min 8 chars)">
                <div id="tok-err" class="alert-bar" style="margin:0;" hidden></div>
                <button type="submit" class="btn-solid">Update password</button>
            </form>
        </div>
    `);
    document.getElementById("reset-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
            await api("/api/auth/reset-password", { method: "POST", body: JSON.stringify({ token, new_password: fd.get("new_password") }) });
            toast("Password updated — please sign in");
            window.location.hash = "#/login";
        } catch (err) {
            const el = document.getElementById("tok-err");
            el.textContent = err.message;
            el.hidden = false;
        }
    });
}
