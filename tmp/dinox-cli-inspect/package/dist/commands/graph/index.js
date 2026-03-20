import { printYaml } from '../../utils/output.js';
import { sendDaemonRequest } from '../../daemon/client.js';
import { ensureDaemonRunning } from '../../daemon/ensure.js';
import { DinoxError } from '../../utils/errors.js';
import { loadConfig } from '../../config/store.js';
import { resolveConfig } from '../../config/resolve.js';
import { connectPowerSync } from '../../powersync/runtime.js';
import { parseSyncTimeoutMs } from '../../utils/syncTimeout.js';
import { getBacklinks, getGraphStats, getOutlinks, getRelatedNotes } from './repo.js';
function parseDepth(value) {
    if (value === undefined || value === null || value === '') {
        return 2;
    }
    if (typeof value !== 'string') {
        throw new DinoxError('--depth must be a positive integer');
    }
    const trimmed = value.trim();
    if (!/^\d+$/.test(trimmed)) {
        throw new DinoxError('--depth must be a positive integer');
    }
    const parsed = Number(trimmed);
    if (!Number.isFinite(parsed) || parsed <= 0 || parsed > 5) {
        throw new DinoxError('--depth must be between 1 and 5');
    }
    return Math.trunc(parsed);
}
async function withOfflineDb(command, fn) {
    const globals = command.optsWithGlobals?.() ?? {};
    const offline = Boolean(globals.offline);
    if (!offline) {
        throw new DinoxError('withOfflineDb called without --offline');
    }
    const config = resolveConfig(await loadConfig());
    const timeoutMs = parseSyncTimeoutMs(globals.syncTimeout) ?? config.sync.timeoutMs;
    const { db } = await connectPowerSync({ config, offline: true, timeoutMs });
    try {
        return await fn(db);
    }
    finally {
        await db.close().catch(() => undefined);
    }
}
export function registerGraphCommands(program) {
    const graph = program.command('graph').description('Query knowledge graph');
    graph
        .command('backlinks')
        .description('Get notes that link to this note')
        .argument('<id>', 'note id')
        .action(async (id, _options, command) => {
        const globals = command.optsWithGlobals?.() ?? {};
        const offline = Boolean(globals.offline);
        if (offline) {
            const result = await withOfflineDb(command, (db) => getBacklinks(db, id));
            printYaml(result);
            return;
        }
        await ensureDaemonRunning();
        const result = await sendDaemonRequest('graph.backlinks', { id });
        printYaml(result);
    });
    graph
        .command('outlinks')
        .description('Get notes that this note links to')
        .argument('<id>', 'note id')
        .action(async (id, _options, command) => {
        const globals = command.optsWithGlobals?.() ?? {};
        const offline = Boolean(globals.offline);
        if (offline) {
            const result = await withOfflineDb(command, (db) => getOutlinks(db, id));
            printYaml(result);
            return;
        }
        await ensureDaemonRunning();
        const result = await sendDaemonRequest('graph.outlinks', { id });
        printYaml(result);
    });
    graph
        .command('stats')
        .description('Get graph statistics')
        .action(async (_options, command) => {
        const globals = command.optsWithGlobals?.() ?? {};
        const offline = Boolean(globals.offline);
        if (offline) {
            const result = await withOfflineDb(command, (db) => getGraphStats(db));
            printYaml(result);
            return;
        }
        await ensureDaemonRunning();
        const result = await sendDaemonRequest('graph.stats');
        printYaml(result);
    });
    graph
        .command('related')
        .description('Get related notes within N degrees of separation')
        .argument('<id>', 'note id')
        .option('--depth <n>', 'degrees of separation (1-5, default: 2)')
        .action(async (id, options, command) => {
        const depth = parseDepth(options.depth);
        const globals = command.optsWithGlobals?.() ?? {};
        const offline = Boolean(globals.offline);
        if (offline) {
            const result = await withOfflineDb(command, (db) => getRelatedNotes(db, id, depth));
            printYaml(result);
            return;
        }
        await ensureDaemonRunning();
        const result = await sendDaemonRequest('graph.related', { id, depth });
        printYaml(result);
    });
    graph.action((_options, command) => {
        command.outputHelp();
    });
}
