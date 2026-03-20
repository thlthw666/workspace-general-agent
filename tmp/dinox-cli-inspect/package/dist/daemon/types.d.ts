export type DaemonRequest = {
    id: string;
    method: string;
    params?: any;
};
export type DaemonResponse = {
    id: string;
    ok: boolean;
    result?: any;
    error?: string;
};
export type DaemonStatus = {
    running: boolean;
    pid?: number;
    port?: number;
    uptime?: number;
    version?: string;
};
export declare const DEFAULT_DAEMON_PORT = 45678;
