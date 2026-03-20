export type SqlFilter = {
    sql: string;
    params: string[];
};
type BuildNoteSearchSqlFilterOptions = {
    expression?: string;
    noteAlias: string;
    resolveZettelBoxNames: (names: string[]) => Promise<string[]>;
};
export declare function buildNoteSearchSqlFilter(options: BuildNoteSearchSqlFilterOptions): Promise<SqlFilter | null>;
export {};
