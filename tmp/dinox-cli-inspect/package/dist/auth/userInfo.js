import { saveConfig } from '../config/store.js';
import { DinoxError } from '../utils/errors.js';
import { createTimeoutSignal, mergeAbortSignals } from '../utils/abort.js';
import { toAuthorizationHeaderValue } from '../utils/authToken.js';
const AUTH_CODE_OK = '000000';
function normalizeOptionalString(value) {
    if (typeof value !== 'string') {
        return undefined;
    }
    const trimmed = value.trim();
    return trimmed.length > 0 ? trimmed : undefined;
}
function normalizeOptionalNullableString(value) {
    const text = normalizeOptionalString(value);
    return text ?? null;
}
function parseUserInfoResult(payload) {
    if (!payload || typeof payload !== 'object') {
        throw new DinoxError('User info response is not a JSON object');
    }
    const body = payload;
    if ('code' in body) {
        const code = String(body.code ?? '');
        if (code && code !== AUTH_CODE_OK) {
            throw new DinoxError(`User info request failed: ${String(body.msg ?? 'unknown error')}`);
        }
        const wrapped = body.data;
        if (!wrapped || typeof wrapped !== 'object') {
            throw new DinoxError('User info response does not include data');
        }
        return wrapped;
    }
    return body;
}
function parseIdentity(payload) {
    const parsed = parseUserInfoResult(payload);
    const userId = normalizeOptionalString(parsed.userId ?? parsed.user_id ?? parsed.id);
    if (!userId) {
        throw new DinoxError('User info response is missing id');
    }
    return {
        userId,
        username: normalizeOptionalNullableString(parsed.username),
        email: normalizeOptionalNullableString(parsed.email),
        syncedAt: new Date().toISOString(),
    };
}
function resolveUserInfoEndpoint(config) {
    const base = normalizeOptionalString(config.powersync.uploadBaseUrl) ?? normalizeOptionalString(config.powersync.tokenEndpoint);
    if (!base) {
        throw new DinoxError('Missing backend base URL for user info');
    }
    try {
        const url = new URL('/auth/userInfo', base);
        return url.toString();
    }
    catch (error) {
        throw new DinoxError(`Invalid backend base URL: ${base}`, { cause: error });
    }
}
export async function fetchUserInfoWithAuthorization(input) {
    const authorization = normalizeOptionalString(input.authorization);
    if (!authorization) {
        throw new DinoxError('Token is required for user info');
    }
    const endpoint = resolveUserInfoEndpoint(input.config);
    const effectiveTimeoutMs = input.timeoutMs ?? input.config.sync.timeoutMs;
    const timeout = typeof effectiveTimeoutMs === 'number' && Number.isFinite(effectiveTimeoutMs) && effectiveTimeoutMs > 0
        ? createTimeoutSignal(effectiveTimeoutMs)
        : null;
    const requestSignal = mergeAbortSignals([input.signal, timeout?.signal]);
    let response;
    try {
        response = await fetch(endpoint, {
            method: 'GET',
            headers: {
                Authorization: toAuthorizationHeaderValue(authorization),
                'Content-Type': 'application/json',
            },
            signal: requestSignal,
        });
    }
    catch (error) {
        if (timeout?.signal.aborted && !input.signal?.aborted) {
            throw new DinoxError(`User info request timed out after ${effectiveTimeoutMs}ms`);
        }
        throw error;
    }
    finally {
        timeout?.cancel();
    }
    if (!response.ok) {
        const body = await response.text().catch(() => '');
        throw new DinoxError(`User info request failed (${response.status}): ${body || endpoint}`);
    }
    const payload = await response.json().catch(() => null);
    return parseIdentity(payload);
}
export async function refreshAndPersistAuthIdentity(rawConfig, resolvedConfig) {
    const authorization = normalizeOptionalString(resolvedConfig.auth.authorization);
    if (!authorization) {
        throw new DinoxError('Token is required to fetch user info');
    }
    const identity = await fetchUserInfoWithAuthorization({
        authorization,
        config: resolvedConfig,
    });
    const nextConfig = {
        ...rawConfig,
        auth: {
            ...(rawConfig.auth ?? {}),
            authorization: rawConfig.auth?.authorization ?? authorization,
            userId: identity.userId,
            username: identity.username,
            email: identity.email,
            userInfoSyncedAt: identity.syncedAt,
        },
    };
    await saveConfig(nextConfig);
    return identity;
}
export async function resolveAuthIdentity(rawConfig, resolvedConfig) {
    const savedUserId = normalizeOptionalString(rawConfig.auth?.userId ?? resolvedConfig.auth.userId);
    const syncedAt = normalizeOptionalString(rawConfig.auth?.userInfoSyncedAt ?? resolvedConfig.auth.userInfoSyncedAt);
    if (savedUserId) {
        return {
            userId: savedUserId,
            username: normalizeOptionalNullableString(rawConfig.auth?.username ?? resolvedConfig.auth.username),
            email: normalizeOptionalNullableString(rawConfig.auth?.email ?? resolvedConfig.auth.email),
            syncedAt: syncedAt ?? new Date().toISOString(),
        };
    }
    throw new DinoxError('Missing persisted userId. Run `dino auth login` first.');
}
