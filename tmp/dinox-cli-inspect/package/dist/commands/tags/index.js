import { loadConfig } from '../../config/store.js';
import { resolveConfig } from '../../config/resolve.js';
import { DinoxError } from '../../utils/errors.js';
import { printYaml } from '../../utils/output.js';
import { parseSyncTimeoutMs } from '../../utils/syncTimeout.js';
import { connectPowerSync, waitForIdleDataFlow } from '../../powersync/runtime.js';
import { syncNoteTokenIndex } from '../../powersync/tokenIndex.js';
import { resolveAuthIdentity } from '../../auth/userInfo.js';
import { addTag, listTags } from './repo.js';
async function syncBeforeTagCommand(db, offline, timeoutMs) {
    if (offline) {
        return;
    }
    await waitForIdleDataFlow(db, Math.min(timeoutMs, 10_000));
    await syncNoteTokenIndex(db);
}
async function runTagListCommand(options, command) {
    const globals = command.optsWithGlobals?.() ?? {};
    const offline = Boolean(options.offline ?? globals.offline);
    const jsonOutput = Boolean(options.json ?? globals.json);
    const config = resolveConfig(await loadConfig());
    const timeoutMs = parseSyncTimeoutMs(options.syncTimeout ?? globals.syncTimeout) ?? config.sync.timeoutMs;
    const { db, stale } = await connectPowerSync({ config, offline, timeoutMs });
    try {
        await syncBeforeTagCommand(db, offline, timeoutMs);
        const tags = await listTags(db);
        if (jsonOutput) {
            printYaml({ stale, count: tags.length, tags });
            return;
        }
        if (stale && !offline) {
            console.log('warning: sync timed out; results may be stale');
        }
        if (tags.length === 0) {
            console.log('No tags.');
            return;
        }
        for (const tag of tags) {
            console.log(tag);
        }
    }
    finally {
        await db.close().catch(() => undefined);
    }
}
export function registerTagsCommand(program) {
    const tag = program.command('tag').description('Manage tags');
    tag
        .command('list')
        .description('List tags from c_tag_node')
        .option('--json', 'output machine-readable YAML')
        .option('--offline', 'skip connect/sync and only use local cache')
        .option('--sync-timeout <ms>', 'override sync/connect timeout (milliseconds)')
        .action(runTagListCommand);
    tag
        .command('add')
        .description('Create a new tag in c_tag_node')
        .argument('[name]', 'tag name/path (supports slash hierarchy)')
        .option('--name <string>', 'tag name/path (alternative to positional name)')
        .option('--emoji <string>', 'tag emoji')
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
            throw new DinoxError('Tag name is required. Use `dino tag add <name>` or `dino tag add --name <name>`.');
        }
        if (nameArg && optionName && nameArg.trim() !== optionName.trim()) {
            throw new DinoxError('Conflicting tag name values from positional argument and --name option.');
        }
        const rawConfig = await loadConfig();
        const config = resolveConfig(rawConfig);
        const timeoutMs = parseSyncTimeoutMs(options.syncTimeout ?? globals.syncTimeout) ?? config.sync.timeoutMs;
        const identity = await resolveAuthIdentity(rawConfig, config);
        const { db, stale } = await connectPowerSync({ config, offline, timeoutMs });
        try {
            await syncBeforeTagCommand(db, offline, timeoutMs);
            const result = await addTag(db, {
                name,
                userId: identity.userId,
                emoji: typeof options.emoji === 'string' ? options.emoji : undefined,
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
    tag.action((_options, command) => {
        command.outputHelp();
    });
}
