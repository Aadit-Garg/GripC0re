/* Spark Deck — Friendly Archival Index Card Stack */

import { api } from "../api.js";
import { prefersReducedMotion, state } from "../state.js";
import { openSaveModal, setView } from "../components/ui.js";
import { esc, icon, labelEp } from "../utils.js";

let sparkKeyHandler = null;

export async function renderSpark() {
    if (sparkKeyHandler) {
        document.removeEventListener("keydown", sparkKeyHandler);
        sparkKeyHandler = null;
    }

    const exclude = state.sparkSeen.length ? `?exclude=${encodeURIComponent(state.sparkSeen.join(","))}` : "";
    const p = await api(`/api/spark${exclude}`);
    if (!state.sparkSeen.includes(p.slug)) state.sparkSeen.push(p.slug);
    const total = (state.meta && state.meta.counts.problems) || 6;

    setView(`
        <div class="dossier-topbar" style="max-width:680px;margin:0 auto var(--space-4);">
            <a href="#/explore" class="crumb">${icon("arrowLeft", 13)} Back to Explore</a>
            <span style="font-size:12px;color:var(--ink-muted);">Card ${state.sparkSeen.length} of ${total}</span>
        </div>

        <div class="spark-stage">
            <div class="spark-deck" id="spark-deck-el">
                <div class="deck-ghost deck-ghost-2" aria-hidden="true"></div>
                <div class="deck-ghost deck-ghost-1" aria-hidden="true"></div>
                <article class="spark-card deal-in" id="spark-card-el">
                    <div class="spark-spec-head">
                        <span>${esc(p.domain)} · ${esc(labelEp(p.epistemic_status))}</span>
                        <span>3 min read</span>
                    </div>
                    <h1 class="spark-title">${esc(p.title)}</h1>
                    <p class="prose" style="font-size:15px;">${esc(p.statement)}</p>
                    ${p.primary_open_question ? `<div class="spark-question">${esc(p.primary_open_question)}</div>` : ""}
                    <div class="spark-controls">
                        <div class="inline-row">
                            <a href="#/dossiers/${esc(p.slug)}" class="btn-primary btn-accent">Read briefing ${icon("arrowRight", 14)}</a>
                            <button type="button" class="btn-secondary" id="spark-save">${icon("bookmark", 14)} Save to bench</button>
                        </div>
                        <button type="button" class="btn-ghost" id="spark-next">Next card ${icon("arrowRight", 14)}</button>
                    </div>
                </article>
            </div>

            <div class="spark-shortcuts" aria-label="Keyboard shortcuts">
                <span><kbd>←</kbd> Pass</span>
                <span><kbd>Space</kbd> Open briefing</span>
                <span><kbd>→</kbd> Save to bench</span>
            </div>
        </div>
    `);

    const card = document.getElementById("spark-card-el");
    const deck = document.getElementById("spark-deck-el");

    const nextCard = () => {
        if (state.meta && state.sparkSeen.length >= state.meta.counts.problems) state.sparkSeen = [];
        if (card && !prefersReducedMotion()) {
            card.style.transform = "";
            card.classList.remove("deal-in");
            card.classList.add("deal-out");
            deck?.classList.add("shuffling");
            setTimeout(() => renderSpark(), 180);
        } else {
            renderSpark();
        }
    };

    const saveCard = () => openSaveModal(p.slug, p.title);

    if (card && !prefersReducedMotion()) {
        card.addEventListener("pointermove", (e) => {
            const r = card.getBoundingClientRect();
            const px = (e.clientX - r.left) / r.width - 0.5;
            const py = (e.clientY - r.top) / r.height - 0.5;
            card.style.transform = `perspective(1200px) rotateY(${(px * 5).toFixed(2)}deg) rotateX(${(-py * 4).toFixed(2)}deg)`;
        });
        card.addEventListener("pointerleave", () => { card.style.transform = ""; });
    }

    document.getElementById("spark-save").addEventListener("click", saveCard);
    document.getElementById("spark-next").addEventListener("click", nextCard);

    sparkKeyHandler = (e) => {
        if (!window.location.hash.startsWith("#/spark")) {
            document.removeEventListener("keydown", sparkKeyHandler);
            sparkKeyHandler = null;
            return;
        }
        if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) return;
        if (!document.getElementById("modal-backdrop").hidden) return;
        if (e.key === "ArrowLeft") { e.preventDefault(); nextCard(); }
        else if (e.key === "ArrowRight") { e.preventDefault(); saveCard(); }
        else if (e.key === " ") { e.preventDefault(); window.location.hash = `#/dossiers/${p.slug}`; }
    };
    document.addEventListener("keydown", sparkKeyHandler);
}
