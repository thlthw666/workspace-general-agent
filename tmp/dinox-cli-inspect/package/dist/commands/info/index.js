import { SKILLS_REPO_URL } from '../../constants/links.js';
import { printYaml } from '../../utils/output.js';
import { getPackageVersion } from '../../utils/version.js';
export function registerInfoCommand(program) {
    program
        .command('info')
        .description('Show CLI version info')
        .action((_options, command) => {
        const globals = command.optsWithGlobals?.() ?? {};
        const jsonOutput = Boolean(globals.json);
        const payload = {
            name: 'dino',
            version: getPackageVersion(),
            skills_repo: SKILLS_REPO_URL,
        };
        if (jsonOutput) {
            printYaml(payload);
            return;
        }
        console.log(payload.version);
        console.log(`skills repo: ${payload.skills_repo}`);
    });
}
