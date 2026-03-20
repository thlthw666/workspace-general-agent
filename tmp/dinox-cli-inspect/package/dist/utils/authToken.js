export function normalizeAuthToken(value) {
    if (typeof value !== 'string') {
        return undefined;
    }
    const trimmed = value.trim();
    if (!trimmed) {
        return undefined;
    }
    if (trimmed.toLowerCase().startsWith('bearer ')) {
        const withoutPrefix = trimmed.slice('bearer '.length).trim();
        return withoutPrefix || undefined;
    }
    return trimmed;
}
export function toAuthorizationHeaderValue(token) {
    // Backend expects a standard Authorization header. Be defensive: callers may pass
    // a full "Bearer ..." header value or a raw token.
    const normalized = normalizeAuthToken(token);
    if (!normalized) {
        throw new Error('Missing auth token');
    }
    return `Bearer ${normalized}`;
}
