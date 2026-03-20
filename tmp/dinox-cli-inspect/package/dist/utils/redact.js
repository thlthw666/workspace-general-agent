export function redactAuthorization(authorization) {
    if (!authorization) {
        return undefined;
    }
    const trimmed = authorization.trim();
    if (trimmed.length <= 12) {
        return '***';
    }
    return `${trimmed.slice(0, 6)}...${trimmed.slice(-4)}`;
}
