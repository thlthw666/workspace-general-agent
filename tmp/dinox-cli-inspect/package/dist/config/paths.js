import os from 'node:os';
import path from 'node:path';
const POWERSYNC_DB_FILENAME = 'dinox-cli.sqlite';
function resolveConfigHome() {
    if (process.env.DINOX_CONFIG_DIR) {
        return process.env.DINOX_CONFIG_DIR;
    }
    if (process.platform === 'win32') {
        return process.env.APPDATA ?? path.join(os.homedir(), 'AppData', 'Roaming');
    }
    if (process.platform === 'darwin') {
        return path.join(os.homedir(), 'Library', 'Application Support');
    }
    return process.env.XDG_CONFIG_HOME ?? path.join(os.homedir(), '.config');
}
function resolveDataHome() {
    if (process.env.DINOX_DATA_DIR) {
        return process.env.DINOX_DATA_DIR;
    }
    if (process.platform === 'win32') {
        return process.env.LOCALAPPDATA ?? path.join(os.homedir(), 'AppData', 'Local');
    }
    if (process.platform === 'darwin') {
        // macOS typically stores app data under Application Support.
        return path.join(os.homedir(), 'Library', 'Application Support');
    }
    return process.env.XDG_DATA_HOME ?? path.join(os.homedir(), '.local', 'share');
}
export function getConfigDir() {
    return path.join(resolveConfigHome(), 'dinox');
}
export function getConfigFilePath() {
    return path.join(getConfigDir(), 'config.json');
}
export function getDataDir() {
    return path.join(resolveDataHome(), 'dinox');
}
export function getPowerSyncDbPath() {
    return path.join(getDataDir(), POWERSYNC_DB_FILENAME);
}
