import type { AbstractPowerSyncDatabase, PowerSyncBackendConnector, PowerSyncCredentials } from '@powersync/node';
export type { PowerSyncCredentials } from '@powersync/node';
export type CredentialFetcher = () => Promise<PowerSyncCredentials>;
export type UploadHandler = (database: AbstractPowerSyncDatabase) => Promise<void>;
/**
 * Connector that fetches PowerSync credentials from your backend.
 * This is injectable for testability.
 */
export declare class PowerSyncConnector implements PowerSyncBackendConnector {
    private readonly fetcher;
    private readonly uploader?;
    constructor(fetcher: CredentialFetcher, uploader?: UploadHandler | undefined);
    fetchCredentials(): Promise<PowerSyncCredentials>;
    uploadData(database: AbstractPowerSyncDatabase): Promise<void>;
}
export declare function fetchCredentialsWithAuthorization({ authorization, endpoint, credentialsUrl, timeoutMs, signal, }: {
    authorization: string;
    endpoint: string;
    credentialsUrl: string;
    timeoutMs?: number;
    signal?: AbortSignal;
}): Promise<PowerSyncCredentials>;
