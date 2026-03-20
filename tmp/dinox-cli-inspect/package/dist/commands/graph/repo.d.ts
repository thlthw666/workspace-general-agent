import type { AbstractPowerSyncDatabase } from '@powersync/common';
export type NoteLinkRecord = {
    id: string;
    src_note_id: string;
    dst_note_id: string;
    relation: string | null;
    created_at: string;
};
export type LinkedNote = {
    note_id: string;
    title: string;
    relation: string | null;
    link_created_at: string;
};
export type GraphBacklinksResult = {
    note_id: string;
    backlinks: LinkedNote[];
    count: number;
};
export type GraphOutlinksResult = {
    note_id: string;
    outlinks: LinkedNote[];
    count: number;
};
export type GraphRelatedResult = {
    note_id: string;
    related: LinkedNote[];
    count: number;
    depth: number;
};
export type GraphStatsResult = {
    notes_count: number;
    links_count: number;
    connected_notes_count: number;
    isolated_notes_count: number;
};
export declare function getBacklinks(db: AbstractPowerSyncDatabase, noteId: string): Promise<GraphBacklinksResult>;
export declare function getOutlinks(db: AbstractPowerSyncDatabase, noteId: string): Promise<GraphOutlinksResult>;
export declare function getRelatedNotes(db: AbstractPowerSyncDatabase, noteId: string, depth?: number): Promise<GraphRelatedResult>;
export declare function getGraphStats(db: AbstractPowerSyncDatabase): Promise<GraphStatsResult>;
