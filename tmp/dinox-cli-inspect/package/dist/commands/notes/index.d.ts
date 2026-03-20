import { Command } from 'commander';
import { type NoteSearchField, type NoteSearchResultItem } from './searchOutput.js';
type NoteSearchResponse = {
    meta: {
        query: string;
        returned_count: number;
        total_count: number;
        stale: boolean;
        pagination: {
            limit: number | null;
            offset: number;
            has_more: boolean;
        };
        fields: NoteSearchField[] | null;
        applied_filters: {
            include_deleted: boolean;
            tags_expression: string | null;
            created_at_range: {
                from: string | null;
                to: string | null;
            } | null;
            days: number | null;
            box_names: string[];
            box_ids: string[];
            match_empty_boxes: boolean;
            sql_expression: string | null;
        };
    };
    notes: NoteSearchResultItem[];
};
type BuildNoteSearchResponseInput = {
    query: string;
    notes: NoteSearchResultItem[];
    totalCount: number;
    stale: boolean;
    includeDeleted: boolean;
    limit?: number;
    offset?: number;
    fields?: NoteSearchField[];
    tagsExpression?: string;
    createdAtFrom?: string;
    createdAtTo?: string;
    days?: number;
    boxNames: string[];
    boxIds: string[];
    matchEmptyBoxes: boolean;
    sqlExpression?: string;
};
export declare function buildNoteSearchResponse(input: BuildNoteSearchResponseInput): NoteSearchResponse;
export declare function registerNoteCommands(program: Command): void;
export {};
