import { Command } from 'commander';
type PackageManager = 'npm' | 'pnpm' | 'yarn' | 'bun';
type LogFn = (...parts: unknown[]) => void;
type UpdateCommandDeps = {
    detectPackageManager: () => PackageManager;
    runUpdate: (pm: PackageManager) => Promise<void>;
    getVersion: () => string;
    log: LogFn;
};
export declare function registerUpdateCommand(program: Command, overrides?: Partial<UpdateCommandDeps>): void;
export {};
