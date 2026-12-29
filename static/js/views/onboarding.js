/* Onboarding Wizard — Warm, skippable 3-question flow to curate a new member's feed */

import { api } from "../api.js";
import { state } from "../state.js";
import { refreshAuth, setView, toast } from "../components/ui.js";
import { esc, icon } from "../utils.js";

const DEPTH_OPTIONS = [
    { id: "exploratory", label: "Just poking around", desc: "Big-picture intuition and clear diagrams before math or datasheets." },
    { id: "targeted", label: "Comfortable building", desc: "Practical trade-offs, toolchains, and weekend experiments I can actually run." },
    { id: "narrow", label: "Deep in the weeds", desc: "Primary papers, failure boundaries, and subtle hardware/timing edge cases." },
];

const GOAL_OPTIONS = [
    { id: "read", label: "Read 3-minute briefings", desc: "Discover strange problems worth knowing about." },
    { id: "build", label: "Find weekend projects", desc: "Turn curiosity into a quick simulation or bench test." },
    { id: "document", label: "Share messy bench notes", desc: "Log what worked, what broke, and swap notes with others." },
];

export async function renderOnboarding() {
    if (!state.auth.authenticated) {
        window.location.hash = "#/register";
        return;
    }

    const domains = (state.meta && state.meta.domains) || [
        "EDA & Hardware", "Embedded ML", "Instrumentation", "Power & Control", "RF & Comms", "Systems & Tooling",
    ];
    const prof = state.auth.profile || {};
    let step = 0;
    const selectedTopics = new Set(prof.interests || []);
    let selectedScope = prof.preferred_scope || "targeted";
    let selectedGoal = prof.goal || "read";

    async function saveAndGo(skipped = false) {
        try {
            await api("/api/profiles/me/onboarding", {
                method: "POST",
                body: JSON.stringify({
                    interests: skipped ? [] : [...selectedTopics],
                    preferred_scope: skipped ? null : selectedScope,
                    goal: skipped ? "" : selectedGoal,
                    skipped,
                }),
            });
            await refreshAuth();
            state.explorePersonalized = !skipped && selectedTopics.size > 0;
            toast(skipped ? "All set — browse everything anytime" : "Feed tuned to your curiosity");
            window.location.hash = "#/explore";
        } catch (err) {
            toast(err.message);
        }
    }

    function draw() {
        const dots = [0, 1, 2].map((i) => `<span class="ob-dot${i === step ? " active" : i < step ? " done" : ""}"></span>`).join("");

        let body = "";
        if (step === 0) {
            body = `
                <h1 class="ob-title">What pulls you down a rabbit hole?</h1>
                <p class="ob-copy">Pick a few topics you enjoy — we'll float matching briefings to the top of Explore. You can always change this later.</p>
                <div class="ob-pills">
                    ${domains.map((d) => `
                        <button type="button" class="ob-pill${selectedTopics.has(d) ? " active" : ""}" data-topic="${esc(d)}">
                            ${selectedTopics.has(d) ? icon("check", 13) : ""} ${esc(d)}
                        </button>
                    `).join("")}
                </div>
            `;
        } else if (step === 1) {
            body = `
                <h1 class="ob-title">How deep do you usually like to go?</h1>
                <p class="ob-copy">Helps us highlight briefings that feel right for where you are tonight.</p>
                <div class="ob-cards">
                    ${DEPTH_OPTIONS.map((opt) => `
                        <button type="button" class="ob-option${selectedScope === opt.id ? " active" : ""}" data-scope="${opt.id}">
                            <strong>${esc(opt.label)}</strong>
                            <span>${esc(opt.desc)}</span>
                        </button>
                    `).join("")}
                </div>
            `;
        } else {
            body = `
                <h1 class="ob-title">What brought you to the workshop?</h1>
                <p class="ob-copy">Just helps us greet you with the most useful starting point.</p>
                <div class="ob-cards">
                    ${GOAL_OPTIONS.map((opt) => `
                        <button type="button" class="ob-option${selectedGoal === opt.id ? " active" : ""}" data-goal="${opt.id}">
                            <strong>${esc(opt.label)}</strong>
                            <span>${esc(opt.desc)}</span>
                        </button>
                    `).join("")}
                </div>
            `;
        }

        const root = setView(`
            <div class="ob-shell">
                <div class="ob-head">
                    <div class="ob-dots" aria-label="Step ${step + 1} of 3">${dots}</div>
                    <button type="button" class="btn-ghost btn-sm" id="ob-skip">Skip for now</button>
                </div>
                <div class="ob-card">
                    ${body}
                    <div class="ob-foot">
                        ${step > 0 ? `<button type="button" class="btn-secondary" id="ob-back">${icon("arrowLeft", 14)} Back</button>` : `<span class="field-hint">Step ${step + 1} of 3</span>`}
                        ${step < 2
                            ? `<button type="button" class="btn-primary btn-accent" id="ob-next">Next ${icon("arrowRight", 14)}</button>`
                            : `<button type="button" class="btn-primary btn-accent" id="ob-finish">${icon("check", 14)} Tune my feed</button>`}
                    </div>
                </div>
            </div>
        `);

        root.querySelectorAll("[data-topic]").forEach((btn) => {
            btn.addEventListener("click", () => {
                const t = btn.getAttribute("data-topic");
                if (selectedTopics.has(t)) selectedTopics.delete(t);
                else selectedTopics.add(t);
                draw();
            });
        });
        root.querySelectorAll("[data-scope]").forEach((btn) => {
            btn.addEventListener("click", () => { selectedScope = btn.getAttribute("data-scope"); draw(); });
        });
        root.querySelectorAll("[data-goal]").forEach((btn) => {
            btn.addEventListener("click", () => { selectedGoal = btn.getAttribute("data-goal"); draw(); });
        });
        root.querySelector("#ob-skip").addEventListener("click", () => saveAndGo(true));
        root.querySelector("#ob-back")?.addEventListener("click", () => { step -= 1; draw(); });
        root.querySelector("#ob-next")?.addEventListener("click", () => { step += 1; draw(); });
        root.querySelector("#ob-finish")?.addEventListener("click", () => saveAndGo(false));
    }

    draw();
}
