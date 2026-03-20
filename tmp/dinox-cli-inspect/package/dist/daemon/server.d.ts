import type { DaemonRequest, DaemonResponse } from './types.js';
export declare class DaemonServer {
    private db;
    private server;
    private startTime;
    initialize(): Promise<void>;
    handleRequest(req: DaemonRequest): Promise<DaemonResponse>;
    start(port: number): Promise<void>;
    stop(): Promise<void>;
}
