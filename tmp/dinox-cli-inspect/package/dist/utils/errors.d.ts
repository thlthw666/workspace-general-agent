export type DinoxErrorOptions = {
    exitCode?: number;
    cause?: unknown;
    details?: unknown;
    code?: string;
    suggestion?: string;
    recoverable?: boolean;
};
export type StructuredErrorPayload = {
    name: string;
    code: string;
    message: string;
    recoverable: boolean;
    suggestion?: string;
    details?: unknown;
    stack?: string;
};
export declare class DinoxError extends Error {
    readonly exitCode: number;
    readonly details?: unknown;
    readonly code?: string;
    readonly suggestion?: string;
    readonly recoverable: boolean;
    constructor(message: string, options?: DinoxErrorOptions);
}
export declare function isDinoxError(error: unknown): error is DinoxError;
export declare function buildStructuredErrorPayload(error: unknown, verbose: boolean): StructuredErrorPayload;
