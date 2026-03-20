export type DinoxConfig = {
    auth?: {
        /**
         * Login token string (pass the raw token string; do not include a Bearer prefix).
         */
        authorization?: string;
        /**
         * Backend user id from /auth/userInfo.
         */
        userId?: string;
        username?: string | null;
        email?: string | null;
        userInfoSyncedAt?: string;
    };
    powersync?: {
        /** PowerSync sync service endpoint (downloads/subscriptions). */
        endpoint?: string;
        /** Endpoint that exchanges Authorization for PowerSync credentials. */
        tokenEndpoint?: string;
        /** Base URL for upload endpoints. */
        uploadBaseUrl?: string;
        /** Defaults to /powersync/v4/uploadData */
        uploadV4Path?: string;
        /** Defaults to /powersync/v2/uploadData */
        uploadV2Path?: string;
    };
    sync?: {
        /** Default sync/connect timeout in milliseconds. */
        timeoutMs?: number;
    };
};
export type ResolvedDinoxConfig = {
    auth: {
        authorization?: string;
        userId?: string;
        username?: string | null;
        email?: string | null;
        userInfoSyncedAt?: string;
    };
    powersync: {
        endpoint: string;
        tokenEndpoint: string;
        uploadBaseUrl: string;
        uploadV4Path: string;
        uploadV2Path: string;
    };
    sync: {
        timeoutMs: number;
    };
};
