import { createTimeoutSignal, mergeAbortSignals } from '../utils/abort.js';
import { toAuthorizationHeaderValue } from '../utils/authToken.js';
/**
 * Connector that fetches PowerSync credentials from your backend.
 * This is injectable for testability.
 */
export class PowerSyncConnector {
    fetcher;
    uploader;
    constructor(fetcher, uploader) {
        this.fetcher = fetcher;
        this.uploader = uploader;
    }
    async fetchCredentials() {
        const credentials = await this.fetcher();
        if (!credentials?.endpoint || !credentials?.token) {
            throw new Error('PowerSync credentials must include endpoint and token');
        }
        return credentials;
    }
    async uploadData(database) {
        if (!this.uploader) {
            return;
        }
        await this.uploader(database);
    }
}
export async function fetchCredentialsWithAuthorization({ authorization, endpoint, credentialsUrl, timeoutMs, signal, }) {
    if (!authorization) {
        throw new Error('PowerSync credential exchange requires an authorization token');
    }
    if (!endpoint) {
        throw new Error('PowerSync credential exchange requires an endpoint');
    }
    if (!credentialsUrl) {
        throw new Error('PowerSync credential exchange requires a token endpoint');
    }
    const timeout = typeof timeoutMs === 'number' && Number.isFinite(timeoutMs) && timeoutMs > 0
        ? createTimeoutSignal(timeoutMs)
        : null;
    const requestSignal = mergeAbortSignals([signal, timeout?.signal]);
    let response;
    try {
        response = await fetch(credentialsUrl, {
            method: 'GET',
            headers: {
                Authorization: toAuthorizationHeaderValue(authorization),
                'Content-Type': 'application/json',
            },
            signal: requestSignal,
        });
    }
    catch (error) {
        if (timeout?.signal.aborted && !signal?.aborted) {
            throw new Error(`PowerSync credential exchange timed out after ${timeoutMs}ms`);
        }
        throw error;
    }
    finally {
        timeout?.cancel();
    }
    if (!response.ok) {
        const errorText = await response.text().catch(() => '');
        throw new Error(`Received ${response.status} from ${credentialsUrl}: ${errorText}`);
    }
    const payload = await response.json().catch(() => null);
    const token = payload?.token ?? payload?.data?.token ?? null;
    const endpointFromPayload = payload?.endpoint ?? payload?.data?.endpoint ?? null;
    if (!token) {
        throw new Error('PowerSync credential response did not include a token');
    }
    return {
        endpoint: endpointFromPayload ?? endpoint,
        token,
    };
}
