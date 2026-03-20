import { POWERSYNC_DEFAULT_ENDPOINT, POWERSYNC_DEFAULT_TOKEN_ENDPOINT, POWERSYNC_DEFAULT_UPLOAD_BASE_URL, } from './serviceEndpoints.js';
import { normalizeAuthToken } from '../utils/authToken.js';
const DEFAULT_UPLOAD_V4_PATH = '/powersync/v4/uploadData';
const DEFAULT_UPLOAD_V2_PATH = '/powersync/v2/uploadData';
const DEFAULT_SYNC_TIMEOUT_MS = 300_000;
function nonEmptyString(value) {
    if (typeof value !== 'string') {
        return undefined;
    }
    const trimmed = value.trim();
    return trimmed.length > 0 ? trimmed : undefined;
}
function parsePositiveInt(value) {
    if (typeof value !== 'string' && typeof value !== 'number') {
        return undefined;
    }
    const parsed = Number(value);
    if (!Number.isFinite(parsed) || parsed <= 0) {
        return undefined;
    }
    return Math.trunc(parsed);
}
export function resolveConfig(raw) {
    const fileAuth = normalizeAuthToken(raw.auth?.authorization);
    const fileUserId = nonEmptyString(raw.auth?.userId);
    const fileUsername = nonEmptyString(raw.auth?.username ?? undefined) ?? raw.auth?.username ?? undefined;
    const fileEmail = nonEmptyString(raw.auth?.email ?? undefined) ?? raw.auth?.email ?? undefined;
    const fileUserInfoSyncedAt = nonEmptyString(raw.auth?.userInfoSyncedAt);
    const fileTokenEndpoint = nonEmptyString(raw.powersync?.tokenEndpoint);
    const fileUploadV4Path = nonEmptyString(raw.powersync?.uploadV4Path);
    const fileUploadV2Path = nonEmptyString(raw.powersync?.uploadV2Path);
    const fileTimeoutMs = parsePositiveInt(raw.sync?.timeoutMs);
    const envAuth = normalizeAuthToken(process.env.DINOX_AUTHORIZATION);
    const envTokenEndpoint = nonEmptyString(process.env.DINOX_POWERSYNC_TOKEN_ENDPOINT) ?? nonEmptyString(process.env.POWERSYNC_TOKEN_ENDPOINT);
    const envUploadV4Path = nonEmptyString(process.env.DINOX_POWERSYNC_UPLOAD_V4_PATH);
    const envUploadV2Path = nonEmptyString(process.env.DINOX_POWERSYNC_UPLOAD_V2_PATH);
    const envTimeoutMs = parsePositiveInt(process.env.DINOX_SYNC_TIMEOUT_MS);
    return {
        auth: {
            authorization: envAuth ?? fileAuth,
            userId: fileUserId,
            username: fileUsername,
            email: fileEmail,
            userInfoSyncedAt: fileUserInfoSyncedAt,
        },
        powersync: {
            endpoint: POWERSYNC_DEFAULT_ENDPOINT,
            tokenEndpoint: envTokenEndpoint ?? fileTokenEndpoint ?? POWERSYNC_DEFAULT_TOKEN_ENDPOINT,
            uploadBaseUrl: POWERSYNC_DEFAULT_UPLOAD_BASE_URL,
            uploadV4Path: envUploadV4Path ?? fileUploadV4Path ?? DEFAULT_UPLOAD_V4_PATH,
            uploadV2Path: envUploadV2Path ?? fileUploadV2Path ?? DEFAULT_UPLOAD_V2_PATH,
        },
        sync: {
            timeoutMs: envTimeoutMs ?? fileTimeoutMs ?? DEFAULT_SYNC_TIMEOUT_MS,
        },
    };
}
