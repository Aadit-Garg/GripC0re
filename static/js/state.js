/* GripC0re Shared Client State & Theme/Motion Preferences */

export const state = {
    meta: null,
    auth: { authenticated: false, user: null, profile: null, level: null, gp_balance: 0, permissions: [] },
    exploreTab: "dossiers",     // "dossiers" | "signals"
    exploreFilters: { domain: "", q: "" },
    explorePersonalized: true,  // uses saved interests when signed in
    signalFilters: { card_type: "", q: "" },
    workbenchTab: "trays",      // "trays" | "investigations" | "studio" | "ai"
    studioMode: "diagram",      // "diagram" | "dossier"
    challengeTab: "quests",     // "quests" | "rewards" | "leaderboard" | "ledger"
    settingsTab: "byok",        // "byok" | "profile" | "sessions"
    adminTab: "queue",          // "queue" | "users" | "audit"
    sparkSeen: [],
    prefillProblemSlug: null,   // passed when starting Investigation from a Dossier Next Step
    previewTheme: "paper",
};

export function can(perm) {
    return Boolean(state.auth.authenticated && (state.auth.permissions || []).includes(perm));
}

export function prefersReducedMotion() {
    return document.documentElement.getAttribute("data-motion") === "reduced";
}

export function applyTheme(theme) {
    const t = theme === "dark" ? "dark" : "paper";
    document.documentElement.setAttribute("data-theme", t);
    localStorage.setItem("gripc0re-theme", t);
    state.previewTheme = t;
    const icon = document.getElementById("theme-icon");
    if (icon && window.gripIcon) {
        const body = t === "paper"
            ? '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>'
            : '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/>';
        icon.innerHTML = body;
        icon.classList.remove("theme-spin");
        void icon.offsetWidth;
        icon.classList.add("theme-spin");
    }
}

export function applyMotion(mode) {
    const m = mode === "reduced" ? "reduced" : "full";
    document.documentElement.setAttribute("data-motion", m);
    localStorage.setItem("gripc0re-motion", m);
    const btn = document.getElementById("motion-toggle");
    if (btn) btn.textContent = m === "full" ? "Motion: On" : "Motion: Reduced";
}
