import type { AbstractPowerSyncDatabase } from '@powersync/common';
export type NoteTokenIndexResult = {
    scanned: number;
    reindexed: number;
    skipped: number;
    removed: number;
    ftsRowsUpserted: number;
    cursor: {
        updatedAt: string;
        id: string;
    };
};
export declare function syncNoteTokenIndex(db: AbstractPowerSyncDatabase, options?: {
    batchSize?: number;
    nowIso?: () => string;
    tokenize?: (text: string, limit?: number) => string[];
}): Promise<NoteTokenIndexResult>;
