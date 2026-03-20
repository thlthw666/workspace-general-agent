import fs from 'node:fs/promises';
import { loadConfig, saveConfig } from '../../config/store.js';
import { resolveConfig } from '../../config/resolve.js';
import { getPowerSyncDbPath } from '../../config/paths.js';
import { redactAuthorization } from '../../utils/redact.js';
import { DinoxError } from '../../utils/errors.js';
import { printYaml } from '../../utils/output.js';
import { parseSyncTimeoutMs } from '../../utils/syncTimeout.js';
import { normalizeAuthToken } from '../../utils/authToken.js';
import { refreshAndPersistAuthIdentity } from '../../auth/userInfo.js';
import { connectPowerSync, getStatusSnapshot } from '../../powersync/runtime.js';
import { fetchCredentialsWithAuthorization } from '../../powersync/connector.js';
import { runSingleSyncPass } from '../../powersync/syncPass.js';
async function removeSqliteArtifacts(dbPath) {
    const artifacts = ['', '-wal', '-shm'];
    for (const suffix of artifacts) {
        await fs.rm(`${dbPath}${suffix}`, { force: true }).catch(() => undefined);
    }
}
export function registerAuthCommands(program) {
    const auth = program
        .command('auth')
        .description('Authentication and PowerSync connectivity commands');
    auth
        .command('login')
        .description('Save login token and verify PowerSync connectivity')
        .argument('<token>', 'login token (pass the raw token string, without Bearer prefix)')
        .action(async (token, _options, command) => {
        const rawToken = normalizeAuthToken(token);
        if (!rawToken) {
            throw new DinoxError('Token is required');
        }
        const config = await loadConfig();
        config.auth = { ...(config.auth ?? {}), authorization: rawToken };
        await saveConfig(config);
        const resolved = resolveConfig(config);
        const globals = command.optsWithGlobals?.() ?? {};
        const timeoutMs = parseSyncTimeoutMs(globals.syncTimeout) ?? resolved.sync.timeoutMs;
        const jsonOutput = Boolean(globals.json);
        // 1) Token exchange sanity check.
        await fetchCredentialsWithAuthorization({
            authorization: rawToken,
            endpoint: resolved.powersync.endpoint,
            credentialsUrl: resolved.powersync.tokenEndpoint,
            timeoutMs,
        });
        // 1.5) Fetch and persist user identity.
        const identity = await refreshAndPersistAuthIdentity(config, resolved);
        // 2) Connect + initial sync.
        const { db, dbPath, stale } = await connectPowerSync({
            config: resolved,
            offline: false,
            timeoutMs,
        });
        try {
            await runSingleSyncPass(db, timeoutMs);
            const status = getStatusSnapshot(db);
            const result = {
                ok: true,
                verified: true,
                endpoint: resolved.powersync.endpoint,
                dbPath,
                stale,
                lastSyncedAt: status.lastSyncedAt,
                userId: identity.userId,
            };
            if (jsonOutput) {
                printYaml(result);
            }
            else {
                console.log('Login verified.');
                console.log(`- endpoint: ${result.endpoint}`);
                console.log(`- db: ${result.dbPath}`);
                console.log(`- userId: ${result.userId}`);
                if (result.lastSyncedAt) {
                    console.log(`- lastSyncedAt: ${result.lastSyncedAt}`);
                }
                if (stale) {
                    console.log('- warning: initial sync timed out; local cache may be stale');
                }
            }
        }
        finally {
            await db.close().catch(() => undefined);
        }
    });
    auth
        .command('logout')
        .description('Clear saved login token')
        .option('--clear-local-db', 'delete the local PowerSync SQLite database')
        .action(async (options) => {
        const config = await loadConfig();
        if (config.auth) {
            config.auth.authorization = undefined;
            config.auth.userId = undefined;
            config.auth.username = undefined;
            config.auth.email = undefined;
            config.auth.userInfoSyncedAt = undefined;
        }
        await saveConfig(config);
        if (options.clearLocalDb) {
            const dbPath = getPowerSyncDbPath();
            await removeSqliteArtifacts(dbPath);
        }
    });
    auth
        .command('status')
        .description('Show current login and sync status')
        .action(async (_options, command) => {
        const config = await loadConfig();
        const resolved = resolveConfig(config);
        const globals = command.optsWithGlobals?.() ?? {};
        const offline = Boolean(globals.offline);
        const jsonOutput = Boolean(globals.json);
        const timeoutMs = parseSyncTimeoutMs(globals.syncTimeout) ?? resolved.sync.timeoutMs;
        const dbPath = getPowerSyncDbPath();
        const base = {
            loggedIn: Boolean(resolved.auth.authorization),
            authorization: redactAuthorization(resolved.auth.authorization),
            userId: resolved.auth.userId ?? null,
            username: resolved.auth.username ?? null,
            email: resolved.auth.email ?? null,
            powersync: {
                endpoint: resolved.powersync.endpoint ?? null,
                tokenEndpoint: resolved.powersync.tokenEndpoint ?? null,
                uploadBaseUrl: resolved.powersync.uploadBaseUrl ?? null,
                uploadV4Path: resolved.powersync.uploadV4Path,
                uploadV2Path: resolved.powersync.uploadV2Path,
            },
            dbPath,
        };
        if (offline || !resolved.auth.authorization || !resolved.powersync.endpoint || !resolved.powersync.tokenEndpoint) {
            const payload = { ...base, offline: true };
            if (jsonOutput) {
                printYaml(payload);
            }
            else {
                console.log(`loggedIn: ${payload.loggedIn ? 'yes' : 'no'}`);
                if (payload.userId) {
                    console.log(`userId: ${payload.userId}`);
                }
                console.log(`db: ${payload.dbPath}`);
                console.log(`powersync.endpoint: ${payload.powersync.endpoint ?? '(unset)'}`);
                console.log(`powersync.tokenEndpoint: ${payload.powersync.tokenEndpoint ?? '(unset)'}`);
                console.log(`powersync.uploadBaseUrl: ${payload.powersync.uploadBaseUrl ?? '(unset)'}`);
            }
            return;
        }
        const { db, stale } = await connectPowerSync({
            config: resolved,
            offline: false,
            timeoutMs,
        });
        try {
            const status = getStatusSnapshot(db);
            const payload = { ...base, offline: false, stale, status };
            if (jsonOutput) {
                printYaml(payload);
            }
            else {
                console.log(`loggedIn: ${payload.loggedIn ? 'yes' : 'no'}`);
                if (payload.userId) {
                    console.log(`userId: ${payload.userId}`);
                }
                console.log(`db: ${payload.dbPath}`);
                console.log(`connected: ${payload.status.connected ? 'yes' : 'no'}`);
                if (payload.status.lastSyncedAt) {
                    console.log(`lastSyncedAt: ${payload.status.lastSyncedAt}`);
                }
                console.log(`dataFlow: downloading=${payload.status.dataFlowStatus.downloading} uploading=${payload.status.dataFlowStatus.uploading}`);
                if (payload.stale) {
                    console.log('warning: sync timed out; local cache may be stale');
                }
            }
        }
        finally {
            await db.close().catch(() => undefined);
        }
    });
    auth.action((_options, command) => {
        command.outputHelp();
    });
}
