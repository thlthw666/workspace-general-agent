import { DinoxError } from '../../utils/errors.js';
const DATE_ONLY_RE = /^(\d{4})-(\d{2})-(\d{2})$/;
const DAY_MS = 24 * 60 * 60 * 1000;
function parseUtcDateOnly(value) {
    const match = value.match(DATE_ONLY_RE);
    if (!match) {
        return null;
    }
    const year = Number(match[1]);
    const month = Number(match[2]);
    const day = Number(match[3]);
    const utc = new Date(Date.UTC(year, month - 1, day));
    if (utc.getUTCFullYear() !== year ||
        utc.getUTCMonth() !== month - 1 ||
        utc.getUTCDate() !== day) {
        return null;
    }
    return utc;
}
function parseDateInput(value, optionName) {
    if (typeof value !== 'string') {
        return undefined;
    }
    const raw = value.trim();
    if (!raw) {
        throw new DinoxError(`${optionName} requires a non-empty date value`);
    }
    const isDateOnly = DATE_ONLY_RE.test(raw);
    const dateOnly = parseUtcDateOnly(raw);
    if (dateOnly) {
        if (optionName === '--from') {
            return dateOnly.toISOString();
        }
        return new Date(dateOnly.getTime() + DAY_MS - 1).toISOString();
    }
    if (isDateOnly) {
        throw new DinoxError(`${optionName} must be a valid date (YYYY-MM-DD or ISO datetime)`);
    }
    const parsed = new Date(raw);
    if (Number.isNaN(parsed.getTime())) {
        throw new DinoxError(`${optionName} must be a valid date (YYYY-MM-DD or ISO datetime)`);
    }
    return parsed.toISOString();
}
function parseDaysInput(value) {
    if (value === undefined || value === null || value === '') {
        return undefined;
    }
    if (typeof value !== 'string') {
        throw new DinoxError('--days must be a positive integer');
    }
    const trimmed = value.trim();
    if (!/^\d+$/.test(trimmed)) {
        throw new DinoxError('--days must be a positive integer');
    }
    const parsed = Number(trimmed);
    if (!Number.isFinite(parsed) || parsed <= 0) {
        throw new DinoxError('--days must be a positive integer');
    }
    return Math.trunc(parsed);
}
export function parseCreatedAtRange(input, now = new Date()) {
    const from = parseDateInput(input.from, '--from');
    const to = parseDateInput(input.to, '--to');
    const days = parseDaysInput(input.days);
    if (days !== undefined && (from || to)) {
        throw new DinoxError('--days cannot be used together with --from/--to');
    }
    if (days !== undefined) {
        const nowIso = now.toISOString();
        const todayUtcStart = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate(), 0, 0, 0, 0);
        const fromUtc = new Date(todayUtcStart - (days - 1) * DAY_MS).toISOString();
        return {
            createdAtFrom: fromUtc,
            createdAtTo: nowIso,
        };
    }
    if (from && to && from > to) {
        throw new DinoxError('--from must be earlier than or equal to --to');
    }
    return {
        createdAtFrom: from,
        createdAtTo: to,
    };
}
