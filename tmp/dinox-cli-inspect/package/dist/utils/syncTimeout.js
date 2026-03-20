import { DinoxError } from './errors.js';
export function parseSyncTimeoutMs(value) {
    if (value === undefined || value === null) {
        return undefined;
    }
    const text = typeof value === 'string' ? value.trim() : typeof value === 'number' ? String(value) : '';
    if (!text) {
        return undefined;
    }
    // Commander options are typically strings; be strict and fail fast for non-integers.
    if (!/^\d+$/.test(text)) {
        throw new DinoxError('--sync-timeout must be a positive integer');
    }
    const parsed = Number(text);
    if (!Number.isSafeInteger(parsed) || parsed <= 0) {
        throw new DinoxError('--sync-timeout must be a positive integer');
    }
    return parsed;
}
