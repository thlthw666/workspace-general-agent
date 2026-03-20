import { UpdateType } from '@powersync/common';
import { createTimeoutSignal, mergeAbortSignals } from '../utils/abort.js';
import { toAuthorizationHeaderValue } from '../utils/authToken.js';
const FATAL_RESPONSE_CODES = [/^22...$/, /^23...$/, /^42501$/];
function shouldFallbackToLegacy(status) {
    return status === 404 || status === 405;
}
function normalizeBaseUrl(baseUrl) {
    return baseUrl.endsWith('/') ? baseUrl.slice(0, -1) : baseUrl;
}
async function readErrorBody(response) {
    const contentType = response.headers.get('content-type') ?? '';
    const text = await response.text().catch(() => '');
    if (contentType.includes('application/json')) {
        try {
            const json = JSON.parse(text);
            const code = json?.error?.code ?? json?.code;
            const message = json?.error?.message ?? json?.message;
            return {
                code: typeof code === 'string' ? code : undefined,
                message: typeof message === 'string' ? message : undefined,
                text,
            };
        }
        catch {
            return { text };
        }
    }
    return { text };
}
function createUploadError(args) {
    const details = args.message ?? args.text;
    const message = details
        ? `PowerSync upload failed (${args.method} ${args.url}) [${args.status}]: ${details}`
        : `PowerSync upload failed (${args.method} ${args.url}) [${args.status}]`;
    const error = new Error(message);
    error.name = 'PowerSyncUploadError';
    error.code = args.code;
    error.status = args.status;
    return error;
}
function isFatalUploadError(error) {
    if (!error || typeof error !== 'object') {
        return false;
    }
    const code = error.code;
    return typeof code === 'string' && FATAL_RESPONSE_CODES.some(regex => regex.test(code));
}
async function dispatchMutation(options) {
    const timeout = typeof options.timeoutMs === 'number' && Number.isFinite(options.timeoutMs) && options.timeoutMs > 0
        ? createTimeoutSignal(options.timeoutMs)
        : null;
    const requestSignal = mergeAbortSignals([options.signal, timeout?.signal]);
    let response;
    try {
        response = await fetch(options.url, {
            method: options.method,
            headers: {
                Authorization: toAuthorizationHeaderValue(options.authorization),
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(options.payload),
            signal: requestSignal,
        });
    }
    catch (error) {
        if (timeout?.signal.aborted && !options.signal?.aborted) {
            const err = new Error(`PowerSync upload timed out (${options.method} ${options.url}) after ${options.timeoutMs}ms`);
            err.name = 'PowerSyncUploadError';
            err.status = 408;
            throw err;
        }
        throw error;
    }
    finally {
        timeout?.cancel();
    }
    if (response.ok) {
        return;
    }
    const body = await readErrorBody(response);
    throw createUploadError({
        status: response.status,
        method: options.method,
        url: options.url,
        code: body.code,
        message: body.message,
        text: body.text,
    });
}
async function uploadTransaction(args) {
    const baseUrl = normalizeBaseUrl(args.uploadBaseUrl);
    const primaryUrl = `${baseUrl}${args.uploadV4Path}`;
    const fallbackUrl = `${baseUrl}${args.uploadV2Path}`;
    for (const op of args.transaction.crud) {
        const record = { table: op.table, data: { ...(op.opData ?? {}), id: op.id } };
        switch (op.op) {
            case UpdateType.PUT:
                try {
                    await dispatchMutation({ authorization: args.authorization, url: primaryUrl, method: 'PUT', payload: record, timeoutMs: args.timeoutMs });
                }
                catch (error) {
                    if (shouldFallbackToLegacy(error?.status)) {
                        await dispatchMutation({ authorization: args.authorization, url: fallbackUrl, method: 'PUT', payload: record, timeoutMs: args.timeoutMs });
                    }
                    else {
                        throw error;
                    }
                }
                break;
            case UpdateType.PATCH:
                try {
                    await dispatchMutation({ authorization: args.authorization, url: primaryUrl, method: 'PATCH', payload: record, timeoutMs: args.timeoutMs });
                }
                catch (error) {
                    if (shouldFallbackToLegacy(error?.status)) {
                        await dispatchMutation({ authorization: args.authorization, url: fallbackUrl, method: 'PATCH', payload: record, timeoutMs: args.timeoutMs });
                    }
                    else {
                        throw error;
                    }
                }
                break;
            case UpdateType.DELETE:
                await dispatchMutation({ authorization: args.authorization, url: fallbackUrl, method: 'DELETE', payload: record, timeoutMs: args.timeoutMs });
                break;
            default:
                break;
        }
    }
}
export function createPowerSyncUploadHandler(options) {
    return async (database) => {
        const transaction = await database.getNextCrudTransaction();
        if (!transaction) {
            return;
        }
        try {
            await uploadTransaction({
                transaction,
                authorization: options.authorization,
                uploadBaseUrl: options.uploadBaseUrl,
                uploadV4Path: options.uploadV4Path,
                uploadV2Path: options.uploadV2Path,
                timeoutMs: options.timeoutMs,
            });
            await transaction.complete();
        }
        catch (error) {
            if (isFatalUploadError(error)) {
                await transaction.complete();
                return;
            }
            throw error;
        }
    };
}
