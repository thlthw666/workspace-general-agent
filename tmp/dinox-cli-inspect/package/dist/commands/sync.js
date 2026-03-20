import { loadConfig } from '../config/store.js';
import { resolveConfig } from '../config/resolve.js';
import { printYaml } from '../utils/output.js';
import { parseSyncTimeoutMs } from '../utils/syncTimeout.js';
import { connectPowerSync, getStatusSnapshot } from '../powersync/runtime.js';
import { runSingleSyncPass } from '../powersync/syncPass.js';
export function registerSyncCommand(program) {
    program
        .command('sync')
        .description('Connect and synchronize local PowerSync database')
        .action(async (_options, command) => {
        const config = resolveConfig(await loadConfig());
        const globals = command.optsWithGlobals?.() ?? {};
        const jsonOutput = Boolean(globals.json);
        const timeoutMs = parseSyncTimeoutMs(globals.syncTimeout) ?? config.sync.timeoutMs;
        const { db, dbPath, stale } = await connectPowerSync({
            config,
            offline: false,
            timeoutMs,
        });
        try {
            const syncPass = await runSingleSyncPass(db, timeoutMs);
            const status = getStatusSnapshot(db);
            const payload = {
                ok: true,
                dbPath,
                stale,
                idle: syncPass.idle,
                uploadEnabled: Boolean(config.powersync.uploadBaseUrl),
                tokenIndex: syncPass.tokenIndex,
                status,
            };
            if (jsonOutput) {
                printYaml(payload);
            }
            else {
                console.log(`db: ${payload.dbPath}`);
                if (!payload.uploadEnabled) {
                    console.log('warning: upload disabled (powersync.uploadBaseUrl is unset)');
                }
                if (payload.status.lastSyncedAt) {
                    console.log(`lastSyncedAt: ${payload.status.lastSyncedAt}`);
                }
                if (payload.stale) {
                    console.log('warning: sync timed out; local cache may be stale');
                }
                if (!payload.idle) {
                    console.log('warning: data flow did not become idle before timeout');
                }
                console.log(`tokenIndex: scanned=${payload.tokenIndex.scanned} reindexed=${payload.tokenIndex.reindexed} skipped=${payload.tokenIndex.skipped} removed=${payload.tokenIndex.removed} ftsRowsUpserted=${payload.tokenIndex.ftsRowsUpserted}`);
            }
        }
        finally {
            await db.close().catch(() => undefined);
        }
    });
}
