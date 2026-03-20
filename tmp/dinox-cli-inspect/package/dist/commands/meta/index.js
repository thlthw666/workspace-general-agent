import { loadConfig } from '../../config/store.js';
import { resolveConfig } from '../../config/resolve.js';
import { printYaml } from '../../utils/output.js';
import { parseSyncTimeoutMs } from '../../utils/syncTimeout.js';
import { connectPowerSync, waitForIdleDataFlow } from '../../powersync/runtime.js';
import { getMetaSchema, getMetaStats } from './repo.js';
async function syncBeforeMetaCommand(db, offline, timeoutMs) {
    if (offline) {
        return;
    }
    await waitForIdleDataFlow(db, Math.min(timeoutMs, 10_000));
}
export function registerMetaCommands(program) {
    const meta = program.command('meta').description('Query Dinox metadata');
    meta
        .command('stats')
        .description('Get metadata stats (notes/tags/boxes)')
        .action(async (_options, command) => {
        const globals = command.optsWithGlobals?.() ?? {};
        const offline = Boolean(globals.offline);
        const config = resolveConfig(await loadConfig());
        const timeoutMs = parseSyncTimeoutMs(globals.syncTimeout) ?? config.sync.timeoutMs;
        const { db, stale } = await connectPowerSync({ config, offline, timeoutMs });
        try {
            await syncBeforeMetaCommand(db, offline, timeoutMs);
            const stats = await getMetaStats(db);
            printYaml({
                stale: offline ? true : stale,
                stats,
            });
        }
        finally {
            await db.close().catch(() => undefined);
        }
    });
    meta
        .command('schema')
        .description('Get structured Dinox data schema for AI integrations')
        .action(() => {
        printYaml(getMetaSchema());
    });
    meta.action((_options, command) => {
        command.outputHelp();
    });
}
