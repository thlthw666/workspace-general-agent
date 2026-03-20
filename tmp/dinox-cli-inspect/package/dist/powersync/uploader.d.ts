import type { UploadHandler } from './connector.js';
export declare function createPowerSyncUploadHandler(options: {
    authorization: string;
    uploadBaseUrl: string;
    uploadV4Path: string;
    uploadV2Path: string;
    timeoutMs?: number;
}): UploadHandler;
