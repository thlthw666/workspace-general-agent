export function createTimeoutSignal(timeoutMs) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    // Best-effort: don't keep the process alive solely for the timeout.
    if (typeof timer.unref === 'function') {
        timer.unref();
    }
    return {
        signal: controller.signal,
        cancel: () => clearTimeout(timer),
    };
}
export function mergeAbortSignals(signals) {
    const filtered = signals.filter(Boolean);
    if (filtered.length === 0) {
        return undefined;
    }
    if (filtered.length === 1) {
        return filtered[0];
    }
    // Node.js 20+ supports AbortSignal.any().
    return AbortSignal.any(filtered);
}
