import type { AbstractPowerSyncDatabase } from '@powersync/common';
export type NoteRow = {
    id: string;
    title: string | null;
    content_md: string | null;
    content_json: string | null;
    content_text: string | null;
    summary: string | null;
    zettel_boxes: string | null;
    tags: string | null;
    created_at: string | null;
    updated_at: string | null;
    is_del: number | null;
    version: number | null;
};
type SearchNotesOptions = {
    includeDeleted: boolean;
    tagsExpression?: string;
    createdAtFrom?: string;
    createdAtTo?: string;
    zettelBoxIds?: string[];
    matchEmptyZettelBoxes?: boolean;
    sqlExpression?: string;
};
export type SearchedNote = {
    id: string;
    title: string;
    summary: string;
    tags: string[];
    created_at: string | null;
    zettel_boxes: string[];
};
export type NoteDetail = {
    id: string;
    created_at: string | null;
    title: string | null;
    type: string | null;
    source: string | null;
    tags: string | null;
    is_del: number | null;
    content_md: string | null;
    zettel_boxes: string[];
};
export type NoteContext = {
    id: string;
    title: string;
    summary: string;
    tags: string[];
    created_at: string | null;
    updated_at: string | null;
    is_del: number | null;
    zettel_boxes: string[];
    links: {
        backlinks: number;
        outlinks: number;
    };
};
export type NotePreview = {
    id: string;
    title: string;
    requested_lines: number;
    total_lines: number;
    returned_lines: number;
    truncated: boolean;
    preview: string;
    updated_at: string | null;
};
export type UpdateNoteResult = {
    id: string;
    updated: boolean;
    tags: string[];
    zettelBoxIds: string[];
};
export declare function searchNotes(db: AbstractPowerSyncDatabase, query: string, options: SearchNotesOptions): Promise<SearchedNote[]>;
export declare function getNote(db: AbstractPowerSyncDatabase, id: string): Promise<NoteRow | null>;
export declare function getNoteContext(db: AbstractPowerSyncDatabase, id: string): Promise<NoteContext | null>;
export declare function getNotePreview(db: AbstractPowerSyncDatabase, id: string, requestedLines: number): Promise<NotePreview | null>;
export declare function getNoteDetails(db: AbstractPowerSyncDatabase, ids: string[]): Promise<NoteDetail[]>;
export declare function getNoteDetail(db: AbstractPowerSyncDatabase, id: string): Promise<NoteDetail | null>;
export declare function createNote(db: AbstractPowerSyncDatabase, input: {
    id: string;
    title: string;
    noteType: 'note' | 'crawl';
    contentMd: string;
    contentText: string;
    contentJson: unknown;
    tags: string[];
    zettelBoxIds: string[];
    userId: string;
    imageDetail?: unknown[];
}): Promise<{
    id: string;
}>;
export declare function validateTagsForCreate(db: AbstractPowerSyncDatabase, requestedTags: string[]): Promise<string[]>;
export declare function validateTagsForUpdate(db: AbstractPowerSyncDatabase, requestedTags: string[]): Promise<string[]>;
export declare function updateNote(db: AbstractPowerSyncDatabase, input: {
    id: string;
    tags?: string[];
    zettelBoxIds?: string[];
}): Promise<UpdateNoteResult>;
export declare function assertNotesUpdatable(db: AbstractPowerSyncDatabase, noteIds: string[]): Promise<void>;
export declare function resolveZettelBoxIdsForCreate(db: AbstractPowerSyncDatabase, requestedNames: string[]): Promise<string[]>;
export declare function resolveZettelBoxIdsForSearch(db: AbstractPowerSyncDatabase, requestedNames: string[]): Promise<string[]>;
export declare function resolveZettelBoxIdsForUpdate(db: AbstractPowerSyncDatabase, requestedNames: string[]): Promise<string[]>;
export declare function softDeleteNote(db: AbstractPowerSyncDatabase, id: string): Promise<void>;
export {};
