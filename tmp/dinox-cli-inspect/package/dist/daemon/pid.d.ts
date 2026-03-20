export declare function getDaemonDir(): string;
export declare function getPidFilePath(): string;
export declare function getPortFilePath(): string;
export declare function savePid(pid: number, port: number): void;
export declare function readPid(): {
    pid: number;
    port: number;
} | null;
export declare function removePid(): void;
export declare function isProcessRunning(pid: number): boolean;
