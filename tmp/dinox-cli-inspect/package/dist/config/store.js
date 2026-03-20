import fs from 'node:fs/promises';
import path from 'node:path';
import { getConfigDir, getConfigFilePath } from './paths.js';
import { generateId } from '../utils/id.js';
import { DinoxError } from '../utils/errors.js';
function isPlainObject(value) {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
}
const FORBIDDEN_KEY_PATH_SEGMENTS = new Set(['__proto__', 'prototype', 'constructor']);
function splitKeyPath(keyPath) {
    const segments = keyPath
        .split('.')
        .map(segment => segment.trim())
        .filter(Boolean);
    for (const segment of segments) {
        const normalized = segment.toLowerCase();
        if (FORBIDDEN_KEY_PATH_SEGMENTS.has(normalized)) {
            throw new DinoxError(`Invalid config key path: ${keyPath}`);
        }
    }
    return segments;
}
async function ensureConfigDir() {
    const dir = getConfigDir();
    await fs.mkdir(dir, { recursive: true, mode: 0o700 });
    return dir;
}
export async function loadConfig() {
    const filePath = getConfigFilePath();
    try {
        const raw = await fs.readFile(filePath, 'utf8');
        const parsed = JSON.parse(raw);
        if (!isPlainObject(parsed)) {
            return {};
        }
        return parsed;
    }
    catch (error) {
        if (error?.code === 'ENOENT') {
            return {};
        }
        throw error;
    }
}
export async function saveConfig(config) {
    const dir = await ensureConfigDir();
    const filePath = getConfigFilePath();
    const tmpPath = path.join(dir, `config.${generateId()}.tmp`);
    const payload = `${JSON.stringify(config, null, 2)}\n`;
    // Write config atomically to avoid partial reads.
    const handle = await fs.open(tmpPath, 'wx', 0o600);
    try {
        await handle.writeFile(payload, 'utf8');
    }
    finally {
        await handle.close();
    }
    if (process.platform !== 'win32') {
        // Best-effort: keep the config private.
        await fs.chmod(tmpPath, 0o600).catch(() => undefined);
    }
    await fs.rename(tmpPath, filePath);
}
function setDeepValue(target, keyPath, value) {
    const segments = splitKeyPath(keyPath);
    if (segments.length === 0) {
        return;
    }
    let cursor = target;
    for (let i = 0; i < segments.length - 1; i += 1) {
        const segment = segments[i];
        const next = cursor[segment];
        if (!isPlainObject(next)) {
            cursor[segment] = {};
        }
        cursor = cursor[segment];
    }
    cursor[segments[segments.length - 1]] = value;
}
function getDeepValue(target, keyPath) {
    const segments = splitKeyPath(keyPath);
    let cursor = target;
    for (const segment of segments) {
        if (!isPlainObject(cursor)) {
            return undefined;
        }
        cursor = cursor[segment];
    }
    return cursor;
}
export async function setConfigValue(keyPath, value) {
    const config = await loadConfig();
    setDeepValue(config, keyPath, value);
    await saveConfig(config);
}
export async function getConfigValue(keyPath) {
    const config = await loadConfig();
    if (!keyPath) {
        return config;
    }
    return getDeepValue(config, keyPath);
}
