import { loadConfig } from '../../config/store.js';
import { resolveConfig } from '../../config/resolve.js';
import { DinoxError } from '../../utils/errors.js';
import { printYaml } from '../../utils/output.js';
import { parseSyncTimeoutMs } from '../../utils/syncTimeout.js';
import { connectPowerSync, waitForIdleDataFlow } from '../../powersync/runtime.js';
import { syncNoteTokenIndex } from '../../powersync/tokenIndex.js';
import { resolveAuthIdentity } from '../../auth/userInfo.js';
import { addBox, listBoxes } from './repo.js';
async function syncBeforeBoxCommand(db, offline, timeoutMs) {
    if (offline) {
        return;
    }
    await waitForIdleDataFlow(db, Math.min(timeoutMs, 10_000));
    await syncNoteTokenIndex(db);
}
async function runBoxListCommand(options, command) {
    const globals = command.optsWithGlobals?.() ?? {};
    const offline = Boolean(options.offline ?? globals.offline);
    const config = resolveConfig(await loadConfig());
    const timeoutMs = parseSyncTimeoutMs(options.syncTimeout ?? globals.syncTimeout) ?? config.sync.timeoutMs;
    const { db } = await connectPowerSync({ config, offline, timeoutMs });
    try {
        await syncBeforeBoxCommand(db, offline, timeoutMs);
        const boxes = await listBoxes(db);
        printYaml(boxes);
    }
    finally {
        await db.close().catch(() => undefined);
    }
}
export function registerBoxesCommand(program) {
    const box = program.command('box').description('Manage zettel boxes');
    box
        .command('list')
        .description('List zettel boxes (id and name) from c_zettel_box')
        .option('--offline', 'skip connect/sync and only use local cache')
        .option('--sync-timeout <ms>', 'override sync/connect timeout (milliseconds)')
        .action(runBoxListCommand);
    box
        .command('add')
        .description('Create a new zettel box in c_zettel_box')
        .argument('[name]', 'box name')
        .option('--name <string>', 'box name (alternative to positional name)')
        .option('--description <string>', 'box purpose/usage description (helps AI route notes to this box)')
        .option('--color <string>', 'box color')
        .option('--json', 'output machine-readable YAML')
        .option('--offline', 'skip connect/sync and only use local cache')
        .option('--sync-timeout <ms>', 'override sync/connect timeout (milliseconds)')
        .action(async (nameArg, options, command) => {
        const globals = command.optsWithGlobals?.() ?? {};
        const offline = Boolean(options.offline ?? globals.offline);
        const jsonOutput = Boolean(options.json ?? globals.json);
        const optionName = typeof options.name === 'string' ? options.name : undefined;
        const name = (nameArg ?? optionName ?? '').trim();
        if (!name) {
            throw new DinoxError('Box name is required. Use `dino box add <name>` or `dino box add --name <name>`.');
        }
        if (nameArg && optionName && nameArg.trim() !== optionName.trim()) {
            throw new DinoxError('Conflicting box name values from positional argument and --name option.');
        }
        const rawConfig = await loadConfig();
        const config = resolveConfig(rawConfig);
        const timeoutMs = parseSyncTimeoutMs(options.syncTimeout ?? globals.syncTimeout) ?? config.sync.timeoutMs;
        const identity = await resolveAuthIdentity(rawConfig, config);
        const { db, stale } = await connectPowerSync({ config, offline, timeoutMs });
        try {
            await syncBeforeBoxCommand(db, offline, timeoutMs);
            const result = await addBox(db, {
                name,
                userId: identity.userId,
                description: typeof options.description === 'string' ? options.description : undefined,
                color: typeof options.color === 'string' ? options.color : undefined,
            });
            if (!offline && !config.powersync.uploadBaseUrl) {
                console.log('warning: upload disabled (powersync.uploadBaseUrl is unset); changes are local-only for now');
            }
            if (!offline) {
                await waitForIdleDataFlow(db, Math.min(timeoutMs, 5_000));
            }
            const payload = { ok: true, stale: offline ? true : stale, ...result };
            if (jsonOutput) {
                printYaml(payload);
                return;
            }
            console.log(result.id);
            if (stale && !offline) {
                console.log('warning: sync timed out; results may be stale');
            }
        }
        finally {
            await db.close().catch(() => undefined);
        }
    });
    box.action((_options, command) => {
        command.outputHelp();
    });
}
