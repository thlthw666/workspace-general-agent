export class DinoxError extends Error {
    exitCode;
    details;
    code;
    suggestion;
    recoverable;
    constructor(message, options) {
        super(message);
        this.name = 'DinoxError';
        this.exitCode = options?.exitCode ?? 1;
        this.details = options?.details;
        this.code = options?.code;
        this.suggestion = options?.suggestion;
        this.recoverable = options?.recoverable ?? true;
        if (options?.cause !== undefined) {
            // Node 16+ supports Error.cause.
            this.cause = options.cause;
        }
    }
}
export function isDinoxError(error) {
    return Boolean(error) && typeof error === 'object' && error.name === 'DinoxError';
}
export function buildStructuredErrorPayload(error, verbose) {
    const message = error instanceof Error ? error.message : String(error);
    const name = error instanceof Error ? error.name : 'Error';
    const stack = error instanceof Error ? error.stack : undefined;
    if (isDinoxError(error)) {
        return {
            name,
            code: error.code ?? 'DINOX_ERROR',
            message,
            recoverable: error.recoverable,
            ...(error.suggestion ? { suggestion: error.suggestion } : {}),
            ...(error.details !== undefined ? { details: error.details } : {}),
            ...(verbose && stack ? { stack } : {}),
        };
    }
    return {
        name,
        code: 'INTERNAL_ERROR',
        message,
        recoverable: false,
        ...(verbose && stack ? { stack } : {}),
    };
}
