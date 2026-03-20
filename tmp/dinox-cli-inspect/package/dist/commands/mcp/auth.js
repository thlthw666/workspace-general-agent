import { timingSafeEqual } from 'node:crypto';
import { DinoxError } from '../../utils/errors.js';
const AUTH_HEADER_RE = /^Bearer\s+(.+)$/i;
export function isLoopbackHost(host) {
    const normalized = host.trim().toLowerCase();
    return normalized === '127.0.0.1' || normalized === 'localhost' || normalized === '::1';
}
export function resolveMCPAuthToken(tokenOption, envToken = process.env.DINOX_MCP_TOKEN) {
    if (tokenOption !== undefined && tokenOption !== null) {
        if (typeof tokenOption !== 'string') {
            throw new DinoxError('--token must be a non-empty string');
        }
        const parsed = tokenOption.trim();
        if (!parsed) {
            throw new DinoxError('--token must be a non-empty string');
        }
        return parsed;
    }
    const fromEnv = envToken?.trim() ?? '';
    return fromEnv || undefined;
}
function readHeaderTokenValue(value) {
    if (typeof value === 'string') {
        const parsed = value.trim();
        return parsed || undefined;
    }
    if (!Array.isArray(value)) {
        return undefined;
    }
    for (const item of value) {
        const parsed = item.trim();
        if (parsed) {
            return parsed;
        }
    }
    return undefined;
}
function readBearerToken(headers) {
    const authorization = readHeaderTokenValue(headers.authorization);
    if (!authorization) {
        return undefined;
    }
    const match = authorization.match(AUTH_HEADER_RE);
    if (!match) {
        return undefined;
    }
    const token = match[1]?.trim() ?? '';
    return token || undefined;
}
function readMCPToken(headers) {
    const bearer = readBearerToken(headers);
    if (bearer) {
        return bearer;
    }
    const raw = readHeaderTokenValue(headers['x-dinox-token']);
    return raw?.trim() || undefined;
}
function secureTokenEquals(left, right) {
    const leftBuffer = Buffer.from(left);
    const rightBuffer = Buffer.from(right);
    if (leftBuffer.length !== rightBuffer.length) {
        return false;
    }
    return timingSafeEqual(leftBuffer, rightBuffer);
}
export function isAuthorizedMCPRequest(headers, expectedToken) {
    if (!expectedToken) {
        return true;
    }
    const provided = readMCPToken(headers);
    if (!provided) {
        return false;
    }
    return secureTokenEquals(provided, expectedToken);
}
