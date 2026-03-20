import { spawn } from 'node:child_process';
import { SKILLS_REPO_URL } from '../constants/links.js';
import { getPackageVersion } from '../utils/version.js';
const PACKAGE_NAME = '@dinoxx/dinox-cli';
function detectPackageManager() {
    const scriptPath = process.argv[1] ?? '';
    if (scriptPath.includes('/.bun/'))
        return 'bun';
    if (scriptPath.includes('/pnpm/'))
        return 'pnpm';
    if (scriptPath.includes('/.yarn/') || scriptPath.includes('/yarn/global'))
        return 'yarn';
    return 'npm';
}
const PM_COMMANDS = {
    npm: { bin: 'npm', args: ['update', '-g', PACKAGE_NAME] },
    pnpm: { bin: 'pnpm', args: ['update', '--global', PACKAGE_NAME] },
    yarn: { bin: 'yarn', args: ['global', 'upgrade', PACKAGE_NAME] },
    bun: { bin: 'bun', args: ['add', '--global', PACKAGE_NAME] },
};
function runUpdate(pm) {
    const { bin, args } = PM_COMMANDS[pm];
    return new Promise((resolve, reject) => {
        const child = spawn(bin, args, { stdio: 'inherit', shell: true });
        child.on('close', (code) => {
            if (code === 0) {
                resolve();
            }
            else {
                reject(new Error(`${bin} exited with code ${code}`));
            }
        });
        child.on('error', reject);
    });
}
function resolveDeps(overrides) {
    return {
        detectPackageManager,
        runUpdate,
        getVersion: getPackageVersion,
        log: console.log,
        ...overrides,
    };
}
function printSkillsReminder(log) {
    log(`skills repo: ${SKILLS_REPO_URL}`);
    log('ai reminder: review and update local Dinox skills after CLI updates (especially dino-dinox and dino-update-cli).');
}
export function registerUpdateCommand(program, overrides = {}) {
    const deps = resolveDeps(overrides);
    program
        .command('update')
        .description(`Update ${PACKAGE_NAME} to the latest version`)
        .action(async () => {
        const pm = deps.detectPackageManager();
        deps.log(`current version: ${deps.getVersion()}`);
        deps.log(`updating ${PACKAGE_NAME} via ${pm}...`);
        await deps.runUpdate(pm);
        deps.log('done');
        printSkillsReminder(deps.log);
    });
}
