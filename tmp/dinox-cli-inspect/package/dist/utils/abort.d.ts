export type TimeoutSignal = {
    signal: AbortSignal;
    cancel: () => void;
};
export declare function createTimeoutSignal(timeoutMs: number): TimeoutSignal;
export declare function mergeAbortSignals(signals: Array<AbortSignal | undefined>): AbortSignal | undefined;
