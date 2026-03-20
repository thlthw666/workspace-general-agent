#!/usr/bin/env node
import { createCli } from './cli.js';
import { buildStructuredErrorPayload, isDinoxError } from './utils/errors.js';
import { printYaml } from './utils/output.js';
function normalizeArgv(argv) {
    // pnpm/npm script forwarding can prepend a standalone "--".
    if (argv[0] === '--') {
        return argv.slice(1);
    }
    return argv;
}
async function main() {
    const program = createCli();
    const argv = normalizeArgv(process.argv.slice(2));
    const executable = process.argv[1] ?? 'dino';
    await program.parseAsync(['node', executable, ...argv]);
}
function shouldOutputJson(argv) {
    return argv.includes('--json');
}
function isVerbose(argv) {
    return argv.includes('--verbose');
}
main().catch((error) => {
    const argv = process.argv;
    const json = shouldOutputJson(argv);
    const verbose = isVerbose(argv);
    const payload = buildStructuredErrorPayload(error, verbose);
    const exitCode = isDinoxError(error) ? error.exitCode : 1;
    process.exitCode = exitCode;
    if (json) {
        printYaml({
            ok: false,
            error: payload,
        });
        return;
    }
    console.error(payload.message);
    if (verbose && payload.stack) {
        console.error(payload.stack);
    }
});
