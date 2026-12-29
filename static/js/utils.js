/* GripC0re Shared Utilities — strict HTML escaping, URL safety, formatters. */

export function esc(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

export function safeUrl(url) {
    if (!url) return null;
    try {
        const parsed = new URL(url, window.location.origin);
        return (parsed.protocol === "http:" || parsed.protocol === "https:") ? parsed.href : null;
    } catch (_) {
        return null;
    }
}

export function icon(name, size = 15, cls = "") {
    return window.gripIcon ? window.gripIcon(name, size, cls) : "";
}

export const labelEp = (s) => ({
    verified: "Verified",
    research_finding: "Research finding",
    interpretation: "Synthesis",
    hypothesis: "Hypothesis",
    unverified: "Unverified",
}[s] || s);

export const labelCard = (t) => ({
    friction: "Fricti0n",
    bridge: "Bridge",
    deep_dive: "Deep Dive",
    opportunity: "0pportunity",
}[t] || t);

export const labelVer = (s) => ({
    verified_primary: "Primary source",
    verified_secondary: "Secondary source",
    needs_review: "Needs review",
    rejected: "Rejected",
}[s] || s);

export const labelRel = (r) => ({
    shares_constraint: "shares constraint",
    enables: "enables",
    contrasts_approach: "contrasts",
    feeds_into: "feeds into",
}[r] || r);

export const statusClass = (s) => ({
    approved: "ok",
    verified: "ok",
    fulfilled: "ok",
    resolved: "ok",
    submitted: "warn",
    needs_review: "warn",
    changes_requested: "warn",
    saved: "warn",
    rejected: "bad",
    invalid: "bad",
    dismissed: "bad",
}[s] || "");

export const linesToArr = (v) => String(v || "").split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
export const csvToArr = (v) => String(v || "").split(",").map((s) => s.trim()).filter(Boolean);
export const countWords = (txt) => (String(txt || "").match(/\S+/g) || []).length;
export const estimateReadMin = (words) => Math.max(1, Math.round((words || 0) / 180));

export function fmtDate(iso) {
    if (!iso) return "";
    try {
        return new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
    } catch (_) {
        return "";
    }
}

export function randomKey() {
    return (crypto && crypto.randomUUID)
        ? crypto.randomUUID()
        : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

export function renderHighlight(snippet, terms) {
    let html = esc(snippet);
    const uniq = [...new Set((terms || []).filter(Boolean))].sort((a, b) => b.length - a.length);
    for (const term of uniq) {
        html = html.replace(
            new RegExp(`(${esc(term).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "gi"),
            '<mark class="hl">$1</mark>'
        );
    }
    return html;
}

export function debounce(fn, ms = 220) {
    let t = null;
    return (...args) => {
        clearTimeout(t);
        t = setTimeout(() => fn(...args), ms);
    };
}

export function downloadSvgMarkup(svgMarkup, filename = "gripc0re-diagram.svg") {
    const blob = new Blob([svgMarkup], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename.endsWith(".svg") ? filename : `${filename}.svg`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
}
