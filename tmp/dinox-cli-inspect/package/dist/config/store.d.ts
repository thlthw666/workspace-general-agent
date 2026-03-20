import type { DinoxConfig } from './types.js';
export declare function loadConfig(): Promise<DinoxConfig>;
export declare function saveConfig(config: DinoxConfig): Promise<void>;
export declare function setConfigValue(keyPath: string, value: unknown): Promise<void>;
export declare function getConfigValue(keyPath?: string): Promise<unknown>;
