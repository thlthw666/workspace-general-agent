import type { AbstractPowerSyncDatabase } from '@powersync/common';
import { type NoteTokenIndexResult } from './tokenIndex.js';
export type SyncPassResult = {
    idle: boolean;
    tokenIndex: NoteTokenIndexResult;
};
export declare function runSingleSyncPass(db: AbstractPowerSyncDatabase, timeoutMs: number): Promise<SyncPassResult>;
