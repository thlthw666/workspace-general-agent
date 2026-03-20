export declare const CONFIG_KEYS: readonly ["sync.timeoutMs"];
export declare const FIXED_CONFIG_KEYS: readonly [];
export declare const READABLE_CONFIG_KEYS: readonly ["sync.timeoutMs"];
export type ConfigKey = (typeof CONFIG_KEYS)[number];
export type FixedConfigKey = (typeof FIXED_CONFIG_KEYS)[number];
export type ReadableConfigKey = (typeof READABLE_CONFIG_KEYS)[number];
export declare function isConfigKey(value: string): value is ConfigKey;
export declare function isFixedConfigKey(value: string): value is FixedConfigKey;
export declare function isReadableConfigKey(value: string): value is ReadableConfigKey;
