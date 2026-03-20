export type ParsedCreatedAtRange = {
    createdAtFrom?: string;
    createdAtTo?: string;
};
export declare function parseCreatedAtRange(input: {
    from?: unknown;
    to?: unknown;
    days?: unknown;
}, now?: Date): ParsedCreatedAtRange;
