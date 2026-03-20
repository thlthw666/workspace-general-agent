import { isConfigKey, isFixedConfigKey, isReadableConfigKey } from '../../config/keys.js';
import { getConfigValue, setConfigValue } from '../../config/store.js';
import { redactAuthorization } from '../../utils/redact.js';
import { DinoxError } from '../../utils/errors.js';
import { printYaml } from '../../utils/output.js';
export function sanitizeConfigForDisplay(config) {
    if (!config || typeof config !== 'object' || Array.isArray(config)) {
        return config;
    }
    const clone = JSON.parse(JSON.stringify(config));
    const auth = clone?.auth;
    if (auth && typeof auth === 'object') {
        auth.authorization = redactAuthorization(auth.authorization);
    }
    delete clone.powersync;
    return clone;
}
export function registerConfigCommands(program) {
    const configCmd = program.command('config').description('Read and write Dinox configuration');
    configCmd
        .command('get')
        .description('Get configuration value')
        .argument('[key]', 'config key (dot path)')
        .action(async (key) => {
        if (key && !isReadableConfigKey(key)) {
            throw new DinoxError(`Unknown config key: ${key}`);
        }
        const value = await getConfigValue(key);
        const redacted = key ? value : sanitizeConfigForDisplay(value);
        printYaml(redacted);
    });
    configCmd
        .command('set')
        .description('Set configuration value')
        .argument('<key>', 'config key (dot path)')
        .argument('<value>', 'value')
        .action(async (key, value) => {
        if (isFixedConfigKey(key)) {
            throw new DinoxError(`${key} is fixed and cannot be changed`);
        }
        if (!isConfigKey(key)) {
            throw new DinoxError(`Unknown config key: ${key}`);
        }
        if (key === 'sync.timeoutMs') {
            const parsed = Number(value);
            if (!Number.isFinite(parsed) || parsed <= 0) {
                throw new DinoxError('sync.timeoutMs must be a positive integer');
            }
            await setConfigValue(key, Math.trunc(parsed));
            return;
        }
        await setConfigValue(key, value);
    });
}
