import type { AbstractPowerSyncDatabase } from '@powersync/common';
export type MetaStats = {
    notes_count: number;
    tags_count: number;
    boxes_count: number;
    latest_note_updated_at: string | null;
};
export type MetaSchema = {
    version: number;
    entities: {
        note_search_result: {
            fields: string[];
            meta_fields: string[];
        };
        note_context: {
            fields: string[];
        };
        graph_stats: {
            fields: string[];
        };
        meta_stats: {
            fields: string[];
        };
    };
};
export declare function getMetaStats(db: AbstractPowerSyncDatabase): Promise<MetaStats>;
export declare function getMetaSchema(): MetaSchema;
