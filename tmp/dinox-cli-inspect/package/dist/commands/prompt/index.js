import { loadConfig } from '../../config/store.js';
import { resolveConfig } from '../../config/resolve.js';
import { DinoxError } from '../../utils/errors.js';
import { printYaml } from '../../utils/output.js';
import { parseSyncTimeoutMs } from '../../utils/syncTimeout.js';
import { connectPowerSync, waitForIdleDataFlow } from '../../powersync/runtime.js';
import { syncNoteTokenIndex } from '../../powersync/tokenIndex.js';
import { resolveAuthIdentity } from '../../auth/userInfo.js';
import { addPrompt, listPrompts } from './repo.js';
async function syncBeforePromptCommand(db, offline, timeoutMs) {
    if (offline) {
        return;
    }
    await waitForIdleDataFlow(db, Math.min(timeoutMs, 10_000));
    await syncNoteTokenIndex(db);
}
async function runPromptListCommand(options, command) {
    const globals = command.optsWithGlobals?.() ?? {};
    const offline = Boolean(options.offline ?? globals.offline);
    const config = resolveConfig(await loadConfig());
    const timeoutMs = parseSyncTimeoutMs(options.syncTimeout ?? globals.syncTimeout) ?? config.sync.timeoutMs;
    const { db } = await connectPowerSync({ config, offline, timeoutMs });
    try {
        await syncBeforePromptCommand(db, offline, timeoutMs);
        const prompts = await listPrompts(db);
        printYaml(prompts);
    }
    finally {
        await db.close().catch(() => undefined);
    }
}
export function registerPromptCommands(program) {
    const prompt = program.command('prompt').description('Manage prompts');
    prompt
        .command('list')
        .description('List prompts from c_cmd (name and cmd)')
        .option('--offline', 'skip connect/sync and only use local cache')
        .option('--sync-timeout <ms>', 'override sync/connect timeout (milliseconds)')
        .action(runPromptListCommand);
    prompt
        .command('add')
        .description('Create a new prompt in c_cmd')
        .option('--name <string>', 'prompt name')
        .option('--cmd <string>', 'prompt command/prompt text')
        .option('--json', 'output machine-readable YAML')
        .option('--offline', 'skip connect/sync and only use local cache')
        .option('--sync-timeout <ms>', 'override sync/connect timeout (milliseconds)')
        .action(async (options, command) => {
        const globals = command.optsWithGlobals?.() ?? {};
        const offline = Boolean(options.offline ?? globals.offline);
        const jsonOutput = Boolean(options.json ?? globals.json);
        const name = typeof options.name === 'string' ? options.name.trim() : '';
        const cmd = typeof options.cmd === 'string' ? options.cmd.trim() : '';
        if (!name) {
            throw new DinoxError('Prompt name is required. Use `dino prompt add --name <name> --cmd <cmd>`.');
        }
        if (!cmd) {
            throw new DinoxError('Prompt cmd is required. Use `dino prompt add --name <name> --cmd <cmd>`.');
        }
        const rawConfig = await loadConfig();
        const config = resolveConfig(rawConfig);
        const timeoutMs = parseSyncTimeoutMs(options.syncTimeout ?? globals.syncTimeout) ?? config.sync.timeoutMs;
        const identity = await resolveAuthIdentity(rawConfig, config);
        const { db, stale } = await connectPowerSync({ config, offline, timeoutMs });
        try {
            await syncBeforePromptCommand(db, offline, timeoutMs);
            const result = await addPrompt(db, {
                name,
                cmd,
                userId: identity.userId,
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
    prompt.action((_options, command) => {
        command.outputHelp();
    });
}
