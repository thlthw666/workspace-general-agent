import type { SearchedNote } from './repo.js';
export declare const NOTE_SEARCH_FIELDS: readonly ["id", "title", "summary", "tags", "created_at", "zettel_boxes"];
export type NoteSearchField = (typeof NOTE_SEARCH_FIELDS)[number];
export type NoteSearchResultItem = Partial<SearchedNote>;
export declare function parseNoteSearchFields(value: unknown, optionName: string): NoteSearchField[] | undefined;
export declare function projectNoteSearchFields(notes: SearchedNote[], fields: NoteSearchField[] | undefined): NoteSearchResultItem[];
