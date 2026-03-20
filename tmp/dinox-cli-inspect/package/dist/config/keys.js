export const CONFIG_KEYS = [
    'sync.timeoutMs',
];
export const FIXED_CONFIG_KEYS = [];
export const READABLE_CONFIG_KEYS = [...CONFIG_KEYS, ...FIXED_CONFIG_KEYS];
export function isConfigKey(value) {
    return CONFIG_KEYS.includes(value);
}
export function isFixedConfigKey(value) {
    return FIXED_CONFIG_KEYS.includes(value);
}
export function isReadableConfigKey(value) {
    return READABLE_CONFIG_KEYS.includes(value);
}
