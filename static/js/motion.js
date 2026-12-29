/* GripC0re Mechanical Motion Helpers — subtle, crisp, reduced-motion safe. */

import { prefersReducedMotion } from "./state.js";

let scrollProgressEl = null;
let navSliderEl = null;
let routeSweepEl = null;
let revealObserver = null;

export function ensureMotionShell() {
    if (!scrollProgressEl) {
        scrollProgressEl = document.createElement("div");
        scrollProgressEl.className = "reading-progress";
        document.body.appendChild(scrollProgressEl);
        window.addEventListener("scroll", () => {
            const doc = document.documentElement;
            const max = doc.scrollHeight - doc.clientHeight;
            const pct = max > 40 ? Math.min(100, (window.scrollY / max) * 100) : 0;
            scrollProgressEl.style.width = `${pct.toFixed(1)}%`;
        }, { passive: true });
    }
    const nav = document.querySelector(".site-nav");
    if (nav && !navSliderEl) {
        navSliderEl = document.createElement("div");
        navSliderEl.className = "nav-slider";
        nav.prepend(navSliderEl);
        nav.classList.add("has-slider");
        window.addEventListener("resize", updateNavSlider);
    }
    initBrandRotor();
    initSecretDelights();
}

let brandRotorInitialized = false;
let triggerExternalRev = null;

function initBrandRotor() {
    if (brandRotorInitialized) return;
    const brand = document.querySelector(".brand");
    const mark = brand && brand.querySelector(".brand-mark");
    const core = brand && brand.querySelector(".brand-core");
    const glow = brand && brand.querySelector(".brand-glow");
    const ring = brand && brand.querySelector(".brand-ring");
    const rpmLabel = brand && brand.querySelector(".brand-rpm");
    const header = document.querySelector(".site-header");
    if (!brand || !mark || !core || !glow) return;
    brandRotorInitialized = true;

    let hovering = false;
    let angle = 0;         // degrees
    let rpm = 0;           // 0 -> 1.0 normalized (redline = 1.0)
    let rafId = null;
    let lastTs = 0;
    let sparkAcc = 0;
    let shockAcc = 0;
    let activeSparks = [];

    function pulseRing() {
        if (!ring) return;
        ring.classList.remove("pulse");
        void ring.offsetWidth;
        ring.classList.add("pulse");
    }

    function spawnSpark(intensity, blueAfterburner = false) {
        const rect = mark.getBoundingClientRect();
        const cx = rect.left + rect.width / 2;
        const cy = rect.top + rect.height / 2;
        // Eject from lower-side contact rim like a screeching tire / grinding wheel
        const side = Math.random() < 0.72 ? Math.PI * (0.06 + Math.random() * 0.5) : Math.random() * Math.PI * 2;
        const rx = cx + Math.cos(side) * 8;
        const ry = cy + Math.sin(side) * 8;
        const tangent = side + Math.PI * 0.46 + (Math.random() - 0.5) * 0.48;
        const speed = 165 + intensity * 290 + Math.random() * 140;
        const len = 6 + intensity * 12 + Math.random() * 7;

        const el = document.createElement("span");
        el.className = `brand-spark${blueAfterburner ? " blue" : ""}`;
        el.style.width = `${len.toFixed(1)}px`;
        el.style.left = `${rx.toFixed(1)}px`;
        el.style.top = `${ry.toFixed(1)}px`;
        document.body.appendChild(el);

        activeSparks.push({
            el,
            x: 0,
            y: 0,
            baseY: ry,
            vx: Math.cos(tangent) * speed,
            vy: Math.sin(tangent) * speed - (30 + Math.random() * 45),
            life: 0,
            maxLife: 0.28 + Math.random() * 0.26,
            bounced: false,
        });
    }

    function clutchBurst(count = 26) {
        if (prefersReducedMotion()) return;
        pulseRing();
        document.body.classList.remove("clutch-shake");
        void document.body.offsetWidth;
        document.body.classList.add("clutch-shake");
        for (let i = 0; i < count; i++) {
            spawnSpark(1, i % 4 === 0);
        }
        startLoop();
    }

    function step(ts) {
        if (!lastTs) lastTs = ts;
        const dt = Math.min(0.05, (ts - lastTs) / 1000);
        lastTs = ts;

        if (prefersReducedMotion()) {
            rpm = 0;
            core.style.transform = "";
            core.style.filter = "";
            glow.style.opacity = "0";
            glow.style.transform = "translate(-50%, -50%) scale(0.45)";
            if (rpmLabel) rpmLabel.classList.remove("live", "redline");
            activeSparks.forEach((s) => s.el.remove());
            activeSparks = [];
            rafId = null;
            return;
        }

        // Exponential engine spool-up on hover; realistic flywheel coast-down on leave
        if (hovering) {
            const accel = 0.34 + rpm * 0.98;
            rpm = Math.min(1, rpm + accel * dt);
        } else {
            rpm = Math.max(0, rpm - (0.34 + rpm * 0.62) * dt);
        }

        // Angular velocity ramps smoothly from 0 -> 2150 deg/sec!
        const degPerSec = 120 * rpm + 2030 * rpm * rpm;
        angle = (angle + degPerSec * dt) % 360;

        // High-RPM vibration tremor above 70%
        const jitter = rpm > 0.70 ? (rpm - 0.70) * 5.2 : 0;
        const jx = jitter ? (Math.random() - 0.5) * jitter : 0;
        const jy = jitter ? (Math.random() - 0.5) * jitter : 0;

        const scale = 1 + rpm * 0.2;
        core.style.transform = `translate(${jx.toFixed(2)}px, ${jy.toFixed(2)}px) rotate(${angle.toFixed(1)}deg) scale(${scale.toFixed(3)})`;

        // Live RPM telemetry under brand
        if (rpmLabel) {
            const shownRpm = Math.round(rpm * rpm * 12400);
            if (rpm > 0.08) {
                rpmLabel.classList.add("live");
                rpmLabel.classList.toggle("redline", rpm >= 0.86);
                rpmLabel.textContent = rpm >= 0.94 ? "REDLINE // 12.4K" : `${shownRpm.toLocaleString()} RPM`;
            } else {
                rpmLabel.classList.remove("live", "redline");
            }
        }

        // Heat bloom behind the spinning core ramps up past ~14% RPM
        const heat = Math.max(0, (rpm - 0.14) / 0.86);
        const pulse = heat > 0.6 ? 0.1 * Math.sin(ts * 0.048) : 0;
        glow.style.opacity = String(Math.min(1, heat * heat * 1.0 + pulse).toFixed(3));
        glow.style.transform = `translate(-50%, -50%) scale(${(0.5 + heat * 1.2 + pulse).toFixed(3)})`;

        // Heat up the core glow (shifts toward incandescent blue-white flash at max redline)
        if (heat > 0.05) {
            const shadowCol = rpm > 0.88 ? "rgba(56, 189, 248, 0.85)" : "rgba(245, 158, 11, 0.9)";
            core.style.filter = `brightness(${(1 + heat * 0.55).toFixed(2)}) drop-shadow(0 0 ${(heat * 12).toFixed(1)}px ${shadowCol})`;
        } else {
            core.style.filter = "";
        }

        // Shockwave rings near redline
        if (hovering && rpm > 0.72) {
            shockAcc += dt;
            if (shockAcc >= 0.42) {
                shockAcc = 0;
                pulseRing();
            }
        } else {
            shockAcc = 0;
        }

        // Tangent spark shower starts around 28% RPM and erupts at redline
        if (hovering && rpm > 0.28) {
            const intensity = (rpm - 0.28) / 0.72;
            const rate = 8 + Math.pow(intensity, 1.65) * 52; // sparks/sec
            sparkAcc += rate * dt;
            while (sparkAcc >= 1 && activeSparks.length < 72) {
                sparkAcc -= 1;
                spawnSpark(intensity, rpm > 0.84 && Math.random() < 0.28);
            }
        } else {
            sparkAcc = 0;
        }

        // Update active sparks with gravity + bouncing off the header bottom border!
        const floorY = header ? header.getBoundingClientRect().bottom - 2 : 70;
        for (let i = activeSparks.length - 1; i >= 0; i--) {
            const s = activeSparks[i];
            s.life += dt;
            if (s.life >= s.maxLife) {
                s.el.remove();
                activeSparks.splice(i, 1);
                continue;
            }
            s.vy += 520 * dt;
            s.vx *= 0.975;
            s.x += s.vx * dt;
            s.y += s.vy * dt;
            const screenY = s.baseY + s.y;
            if (!s.bounced && screenY >= floorY && s.vy > 0) {
                s.bounced = true;
                s.y = floorY - s.baseY;
                s.vy *= -0.45;
                s.vx *= 0.85;
            }
            const rot = Math.atan2(s.vy, s.vx) * (180 / Math.PI);
            const alpha = Math.pow(1 - s.life / s.maxLife, 1.15);
            s.el.style.opacity = alpha.toFixed(3);
            s.el.style.transform = `translate3d(${s.x.toFixed(1)}px, ${s.y.toFixed(1)}px, 0) rotate(${rot.toFixed(1)}deg)`;
        }

        if (hovering || rpm > 0.002 || activeSparks.length > 0) {
            rafId = requestAnimationFrame(step);
        } else {
            rpm = 0;
            core.style.filter = "";
            glow.style.opacity = "0";
            if (rpmLabel) rpmLabel.classList.remove("live", "redline");
            rafId = null;
        }
    }

    const startLoop = () => {
        if (rafId !== null || prefersReducedMotion()) return;
        lastTs = 0;
        rafId = requestAnimationFrame(step);
    };

    brand.addEventListener("pointerenter", () => { hovering = true; startLoop(); });
    brand.addEventListener("pointerleave", () => { hovering = false; startLoop(); });
    brand.addEventListener("click", () => {
        if (rpm > 0.5) clutchBurst(30);
    });

    triggerExternalRev = () => {
        hovering = true;
        rpm = Math.max(rpm, 0.72);
        clutchBurst(24);
        setTimeout(() => { hovering = false; }, 1600);
    };
}

let delightsInitialized = false;
function initSecretDelights() {
    if (delightsInitialized) return;
    delightsInitialized = true;

    // 1. Secret theme toggle radial ripple
    document.getElementById("theme-toggle")?.addEventListener("click", (e) => {
        if (prefersReducedMotion()) return;
        const r = e.currentTarget.getBoundingClientRect();
        const rip = document.createElement("span");
        rip.className = "theme-ripple";
        rip.style.left = `${r.left + r.width / 2}px`;
        rip.style.top = `${r.top + r.height / 2}px`;
        document.body.appendChild(rip);
        setTimeout(() => rip.remove(), 480);
    });

    // 2. Cute floating "+1" spark pop on any save button click
    document.addEventListener("click", (e) => {
        if (prefersReducedMotion()) return;
        const saveBtn = e.target.closest?.(".save-icon-btn");
        if (!saveBtn) return;
        const r = saveBtn.getBoundingClientRect();
        const pop = document.createElement("span");
        pop.className = "mini-spark-pop";
        pop.textContent = "✦";
        pop.style.left = `${r.left + r.width / 2}px`;
        pop.style.top = `${r.top}px`;
        document.body.appendChild(pop);
        setTimeout(() => pop.remove(), 500);
    });

    // 3. Secret triple-click on footer version salute
    const footNote = document.querySelector(".footer-inner > span");
    let footClicks = 0;
    let footTimer = null;
    footNote?.addEventListener("click", () => {
        footClicks += 1;
        clearTimeout(footTimer);
        footTimer = setTimeout(() => { footClicks = 0; }, 650);
        if (footClicks >= 3) {
            footClicks = 0;
            celebrateBurst(footNote);
            const toast = document.getElementById("toast");
            if (toast) {
                toast.textContent = "Built for curious engineers ⚡";
                toast.classList.add("celebrate");
                toast.hidden = false;
                setTimeout(() => { toast.hidden = true; }, 2400);
            }
        }
    });

    // 4. Secret keyboard code: type "rev" anywhere outside inputs to rev the engine!
    let keyBuf = "";
    document.addEventListener("keydown", (e) => {
        if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) return;
        if (e.key.length !== 1) return;
        keyBuf = (keyBuf + e.key.toLowerCase()).slice(-3);
        if (keyBuf === "rev") {
            keyBuf = "";
            triggerExternalRev?.();
        }
    });
}

export function updateNavSlider() {
    if (!navSliderEl) return;
    const nav = document.querySelector(".site-nav");
    const active = nav && nav.querySelector(".nav-pill.active");
    if (!active) {
        navSliderEl.style.opacity = "0";
        return;
    }
    navSliderEl.style.opacity = "1";
    navSliderEl.style.width = `${active.offsetWidth}px`;
    navSliderEl.style.transform = `translateX(${active.offsetLeft}px)`;
}

export function triggerRouteSweep() {
    if (prefersReducedMotion()) return;
    if (!routeSweepEl) {
        routeSweepEl = document.createElement("div");
        routeSweepEl.className = "route-sweep";
        document.body.appendChild(routeSweepEl);
    }
    routeSweepEl.classList.remove("active");
    void routeSweepEl.offsetWidth;
    routeSweepEl.classList.add("active");
}

export function celebrateBurst(originEl = null) {
    if (prefersReducedMotion()) return;
    const rect = originEl
        ? originEl.getBoundingClientRect()
        : { left: window.innerWidth / 2, top: window.innerHeight - 90, width: 0, height: 0 };
    const ox = rect.left + rect.width / 2;
    const oy = rect.top + rect.height / 2;
    const colors = ["var(--accent-primary)", "var(--sig-opportunity)", "var(--sig-bridge)"];
    for (let i = 0; i < 8; i++) {
        const p = document.createElement("span");
        p.className = "burst-particle";
        const angle = (Math.PI * 2 * i) / 8;
        const dist = 28 + Math.random() * 28;
        p.style.left = `${ox}px`;
        p.style.top = `${oy}px`;
        p.style.background = colors[i % colors.length];
        p.style.setProperty("--bx", `${(Math.cos(angle) * dist).toFixed(1)}px`);
        p.style.setProperty("--by", `${(Math.sin(angle) * dist - 8).toFixed(1)}px`);
        document.body.appendChild(p);
        setTimeout(() => p.remove(), 440);
    }
}

export function enhanceView(root) {
    if (prefersReducedMotion()) return;

    root.querySelectorAll(".briefing-row, .sig-card, .p-card, .tray-card").forEach((el, i) => {
        el.classList.add("stagger-item");
        el.style.setProperty("--stagger-delay", `${Math.min(i, 8) * 28}ms`);
    });

    root.querySelectorAll(".xp-fill").forEach((bar) => {
        const target = bar.style.width || "0%";
        bar.style.width = "0%";
        requestAnimationFrame(() => requestAnimationFrame(() => { bar.style.width = target; }));
    });

    if (revealObserver) revealObserver.disconnect();
    const sections = root.querySelectorAll(".article-section");
    if (sections.length && "IntersectionObserver" in window) {
        revealObserver = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add("in-view");
                    revealObserver.unobserve(entry.target);
                }
            });
        }, { threshold: 0.06, rootMargin: "0px 0px -24px 0px" });
        sections.forEach((sec) => {
            if (sec.getBoundingClientRect().top < window.innerHeight * 0.94) {
                sec.classList.add("in-view");
            } else {
                sec.classList.add("reveal");
                revealObserver.observe(sec);
            }
        });
    }

    if (scrollProgressEl) scrollProgressEl.style.width = "0%";
}
