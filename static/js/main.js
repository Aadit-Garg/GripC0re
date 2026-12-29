/* GripC0re v0.5.0 — Zero-Build Native ES Module Entrypoint & 3-Tab Directional Router */

import { applyMotion, applyTheme, prefersReducedMotion, state } from "./state.js";
import { ensureMotionShell, triggerRouteSweep, updateNavSlider } from "./motion.js";
import {
    clearError,
    closeDrawer,
    closeModal,
    openEpistemicModal,
    refreshAuth,
    refreshMeta,
    setTransitionDirection,
    showError,
} from "./components/ui.js";
import { renderExplore } from "./views/explore.js";
import { renderSpark } from "./views/spark.js";
import { renderDossierDetail } from "./views/dossier_detail.js";
import { renderInvestigationDetail, renderWorkbench } from "./views/workbench.js";
import { renderChallenges } from "./views/challenges.js";
import { renderProfile } from "./views/profile.js";
import { renderSettings } from "./views/settings.js";
import { renderAdmin } from "./views/admin.js";
import { renderForgot, renderLogin, renderRegister, renderTokenAction } from "./views/auth.js";
import { renderOnboarding } from "./views/onboarding.js";

const NAV_ORDER = { explore: 0, workbench: 1, challenges: 2 };
let currentNavKey = "explore";

function highlightNav(activeKey) {
    document.querySelectorAll(".nav-pill, .mobile-nav a").forEach((el) => {
        el.classList.toggle("active", el.getAttribute("data-route") === activeKey);
    });
    requestAnimationFrame(updateNavSlider);
}

async function route() {
    clearError();
    const raw = (window.location.hash || "#/explore").replace(/^#\/?/, "");
    const [pathPart, queryPart] = raw.split("?");
    const parts = pathPart.split("/").filter(Boolean);
    const seg = parts[0] || "explore";
    const sub = parts[1] || "";
    const qs = new URLSearchParams(queryPart || "");

    // Compute canonical nav key & handle legacy route redirects cleanly
    let navKey = "explore";
    if (seg === "workbench" || seg === "investigations" || seg === "trays" || seg === "submit") navKey = "workbench";
    else if (seg === "challenges" || seg === "quests") navKey = "challenges";
    else if (seg === "dossiers" && sub === "new") navKey = "workbench";
    else if (["profile", "settings", "admin", "login", "register", "onboarding", "forgot-password", "verify-email", "reset-password"].includes(seg)) navKey = "";

    const oldIdx = NAV_ORDER[currentNavKey];
    const newIdx = NAV_ORDER[navKey];
    const dir = (oldIdx !== undefined && newIdx !== undefined && oldIdx !== newIdx)
        ? (newIdx > oldIdx ? "forward" : "back")
        : "depth";
    setTransitionDirection(dir);
    currentNavKey = navKey || currentNavKey;
    highlightNav(navKey);

    triggerRouteSweep();
    const root = document.getElementById("view-root");
    if (!prefersReducedMotion() && root.innerHTML.trim()) {
        root.classList.add(dir === "back" ? "is-leaving-back" : "is-leaving-forward");
        await new Promise((r) => setTimeout(r, 110));
    }

    try {
        if (seg === "explore" || seg === "discover" || seg === "connections") {
            state.exploreTab = "dossiers";
            await renderExplore();
        } else if (seg === "signals") {
            state.exploreTab = "signals";
            await renderExplore();
        } else if (seg === "spark") {
            await renderSpark();
        } else if (seg === "dossiers" || seg === "problems") {
            if (sub === "new") {
                state.workbenchTab = "studio";
                state.studioMode = "dossier";
                await renderWorkbench();
            } else if (sub) {
                await renderDossierDetail(decodeURIComponent(sub));
            } else {
                state.exploreTab = "dossiers";
                await renderExplore();
            }
        } else if (seg === "submit") {
            state.workbenchTab = "studio";
            state.studioMode = "dossier";
            await renderWorkbench();
        } else if (seg === "trays") {
            state.workbenchTab = "trays";
            await renderWorkbench();
        } else if (seg === "investigations") {
            if (sub) await renderInvestigationDetail(decodeURIComponent(sub));
            else {
                state.workbenchTab = "investigations";
                await renderWorkbench();
            }
        } else if (seg === "workbench") {
            await renderWorkbench();
        } else if (seg === "challenges" || seg === "quests") {
            await renderChallenges();
        } else if (seg === "profile") {
            if (sub) await renderProfile(decodeURIComponent(sub));
            else if (state.auth.authenticated) await renderProfile(state.auth.user.username);
            else renderLogin();
        } else if (seg === "settings") {
            await renderSettings();
        } else if (seg === "admin") {
            await renderAdmin();
        } else if (seg === "login") {
            renderLogin();
        } else if (seg === "register") {
            renderRegister();
        } else if (seg === "onboarding") {
            await renderOnboarding();
        } else if (seg === "forgot-password") {
            renderForgot();
        } else if (seg === "verify-email") {
            renderTokenAction("verify", qs.get("token") || "");
        } else if (seg === "reset-password") {
            renderTokenAction("reset", qs.get("token") || "");
        } else {
            state.exploreTab = "dossiers";
            await renderExplore();
        }
        window.scrollTo({ top: 0 });
    } catch (err) {
        showError(err.message);
    }
}

document.addEventListener("DOMContentLoaded", async () => {
    const savedTheme = localStorage.getItem("gripc0re-theme") || "paper";
    const savedMotion = localStorage.getItem("gripc0re-motion") || "full";
    applyMotion(savedMotion);
    ensureMotionShell();
    applyTheme(savedTheme);

    document.getElementById("theme-toggle").addEventListener("click", () => {
        applyTheme(document.documentElement.getAttribute("data-theme") === "paper" ? "dark" : "paper");
        if (state.auth.authenticated) refreshAuth().catch(() => {});
    });
    document.getElementById("motion-toggle")?.addEventListener("click", () => {
        applyMotion(document.documentElement.getAttribute("data-motion") === "full" ? "reduced" : "full");
    });
    document.getElementById("epistemic-footer-btn")?.addEventListener("click", openEpistemicModal);
    document.getElementById("modal-close")?.addEventListener("click", closeModal);
    document.getElementById("modal-backdrop")?.addEventListener("click", (e) => {
        if (e.target.id === "modal-backdrop") closeModal();
    });
    document.getElementById("drawer-close")?.addEventListener("click", closeDrawer);
    document.getElementById("drawer-backdrop")?.addEventListener("click", (e) => {
        if (e.target.id === "drawer-backdrop") closeDrawer();
    });
    document.getElementById("error-dismiss")?.addEventListener("click", clearError);

    const mobileBtn = document.getElementById("mobile-menu-toggle");
    const mobileNav = document.getElementById("mobile-nav");
    mobileBtn?.addEventListener("click", () => {
        const nextHidden = !mobileNav.hidden;
        mobileNav.hidden = nextHidden;
        mobileBtn.setAttribute("aria-expanded", String(!nextHidden));
    });
    mobileNav?.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => {
        mobileNav.hidden = true;
        mobileBtn?.setAttribute("aria-expanded", "false");
    }));

    document.addEventListener("click", () => {
        const menu = document.getElementById("user-menu");
        if (menu) menu.hidden = true;
    });
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") { closeModal(); closeDrawer(); }
        if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) {
            const s = document.getElementById("discover-search") || document.getElementById("signal-search");
            if (s) { e.preventDefault(); s.focus(); }
        }
    });

    try {
        await Promise.all([refreshMeta(), refreshAuth()]);
    } catch (err) {
        showError(`Could not reach GripC0re API: ${err.message}`);
    }

    window.addEventListener("hashchange", route);
    route();
});
