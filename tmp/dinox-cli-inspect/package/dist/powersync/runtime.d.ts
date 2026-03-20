import { PowerSyncDatabase } from '@powersync/node';
import type { AbstractPowerSyncDatabase, SyncStatusOptions } from '@powersync/common';
import type { ResolvedDinoxConfig } from '../config/types.js';
export type ConnectResult = {
    db: PowerSyncDatabase;
    dbPath: string;
    stale: boolean;
};
export declare function getStatusSnapshot(db: AbstractPowerSyncDatabase): {
    connected: boolean;
    connecting: boolean;
    hasSynced: boolean;
    lastSyncedAt: string | null;
    dataFlowStatus: {
        downloading: boolean;
        uploading: boolean;
        downloadError?: {
            name: string;
            message: string;
        };
        uploadError?: {
            name: string;
            message: string;
        };
    };
    raw: SyncStatusOptions;
};
export declare function openPowerSyncDatabase(): Promise<{
    db: PowerSyncDatabase;
    dbPath: string;
}>;
export declare function connectPowerSync(args: {
    config: ResolvedDinoxConfig;
    offline: boolean;
    timeoutMs: number;
}): Promise<ConnectResult>;
export declare function waitForIdleDataFlow(db: AbstractPowerSyncDatabase, timeoutMs: number): Promise<boolean>;
