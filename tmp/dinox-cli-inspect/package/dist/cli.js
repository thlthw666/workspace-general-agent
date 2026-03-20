import { Command } from 'commander';
import { registerAuthCommands } from './commands/auth/index.js';
import { registerBoxesCommand } from './commands/boxes/index.js';
import { registerConfigCommands } from './commands/config/index.js';
import { registerDaemonCommands } from './daemon/index.js';
import { registerGraphCommands } from './commands/graph/index.js';
import { registerInfoCommand } from './commands/info/index.js';
import { registerMCPCommands } from './commands/mcp/index.js';
import { registerMetaCommands } from './commands/meta/index.js';
import { registerNoteCommands } from './commands/notes/index.js';
import { registerPromptCommands } from './commands/prompt/index.js';
import { registerSyncCommand } from './commands/sync.js';
import { registerUpdateCommand } from './commands/update.js';
import { registerTagsCommand } from './commands/tags/index.js';
import { registerTodoCommands } from './commands/todo/index.js';
import { getPackageVersion } from './utils/version.js';
export function createCli() {
    const program = new Command();
    program
        .name('dino')
        .description('Dinox CLI')
        .version(getPackageVersion())
        .showHelpAfterError();
    program
        .option('--json', 'output machine-readable YAML')
        .option('--offline', 'skip connect/sync and only use local cache')
        .option('--sync-timeout <ms>', 'override sync/connect timeout (milliseconds)')
        .option('--verbose', 'enable verbose logging');
    registerAuthCommands(program);
    registerBoxesCommand(program);
    registerConfigCommands(program);
    registerDaemonCommands(program);
    registerGraphCommands(program);
    registerInfoCommand(program);
    registerMCPCommands(program);
    registerMetaCommands(program);
    registerSyncCommand(program);
    registerUpdateCommand(program);
    registerPromptCommands(program);
    registerTagsCommand(program);
    registerTodoCommands(program);
    registerNoteCommands(program);
    return program;
}
