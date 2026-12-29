/* GripC0re API Client — HTTP-only cookie session credentials, structured errors. */

export async function api(path, options = {}) {
    const res = await fetch(path, {
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", ...(options.headers || {}) },
        ...options,
    });
    if (!res.ok) {
        let detail = `Request failed (${res.status})`;
        try {
            const data = await res.json();
            if (data.detail) {
                detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
            }
        } catch (_) {}
        const err = new Error(detail);
        err.status = res.status;
        throw err;
    }
    return res.status === 204 ? null : res.json();
}
