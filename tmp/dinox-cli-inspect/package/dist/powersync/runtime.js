import fs from 'node:fs/promises';
import { PowerSyncDatabase } from '@powersync/node';
import { getDataDir, getPowerSyncDbPath } from '../config/paths.js';
import { DinoxError } from '../utils/errors.js';
import { createTimeoutSignal } from '../utils/abort.js';
import { AppSchema } from './schema/index.js';
import { PowerSyncConnector, fetchCredentialsWithAuthorization } from './connector.js';
import { createPowerSyncUploadHandler } from './uploader.js';
async function ensureDataDir() {
    const dir = getDataDir();
    await fs.mkdir(dir, { recursive: true, mode: 0o700 });
    return dir;
}
export function getStatusSnapshot(db) {
    const raw = db.currentStatus?.toJSON?.() ?? {};
    const lastSyncedAt = raw.lastSyncedAt instanceof Date ? raw.lastSyncedAt.toISOString() : raw.lastSyncedAt ?? null;
    const dataFlow = raw.dataFlow ?? {};
    return {
        connected: Boolean(raw.connected),
        connecting: Boolean(raw.connecting),
        hasSynced: Boolean(raw.hasSynced),
        lastSyncedAt,
        dataFlowStatus: {
            downloading: Boolean(dataFlow.downloading),
            uploading: Boolean(dataFlow.uploading),
            downloadError: dataFlow.downloadError
                ? { name: dataFlow.downloadError.name ?? 'Error', message: dataFlow.downloadError.message ?? String(dataFlow.downloadError) }
                : undefined,
            uploadError: dataFlow.uploadError
                ? { name: dataFlow.uploadError.name ?? 'Error', message: dataFlow.uploadError.message ?? String(dataFlow.uploadError) }
                : undefined,
        },
        raw,
    };
}
export async function openPowerSyncDatabase() {
    await ensureDataDir();
    const dbPath = getPowerSyncDbPath();
    const db = new PowerSyncDatabase({
        schema: AppSchema,
        database: {
            dbFilename: dbPath,
        },
    });
    // Ensure initialization errors surface early.
    await db.init();
    return { db, dbPath };
}
function assertConfigured(config) {
    if (!config.auth.authorization) {
        throw new DinoxError('Not logged in. Run: dino auth login <token>');
    }
}
export async function connectPowerSync(args) {
    const { db, dbPath } = await openPowerSyncDatabase();
    if (args.offline) {
        return { db, dbPath, stale: true };
    }
    assertConfigured(args.config);
    const uploader = args.config.powersync.uploadBaseUrl
        ? createPowerSyncUploadHandler({
            authorization: args.config.auth.authorization,
            uploadBaseUrl: args.config.powersync.uploadBaseUrl,
            uploadV4Path: args.config.powersync.uploadV4Path,
            uploadV2Path: args.config.powersync.uploadV2Path,
            timeoutMs: args.timeoutMs,
        })
        : undefined;
    const connector = new PowerSyncConnector(async () => {
        return fetchCredentialsWithAuthorization({
            authorization: args.config.auth.authorization,
            endpoint: args.config.powersync.endpoint,
            credentialsUrl: args.config.powersync.tokenEndpoint,
            timeoutMs: args.timeoutMs,
        });
    }, uploader);
    await db.connect(connector);
    const { signal, cancel } = createTimeoutSignal(args.timeoutMs);
    try {
        await db.waitForFirstSync(signal);
        return { db, dbPath, stale: signal.aborted };
    }
    finally {
        cancel();
    }
}
export async function waitForIdleDataFlow(db, timeoutMs) {
    const { signal, cancel } = createTimeoutSignal(timeoutMs);
    try {
        await db.waitForStatus(status => {
            const flow = status.dataFlowStatus;
            return !flow.downloading && !flow.uploading;
        }, signal);
        return !signal.aborted;
    }
    catch {
        return false;
    }
    finally {
        cancel();
    }
}
