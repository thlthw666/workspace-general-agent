import { spawn } from 'child_process';
import { isDaemonRunning } from './client.js';
import { DEFAULT_DAEMON_PORT } from './types.js';
export async function ensureDaemonRunning() {
    if (await isDaemonRunning()) {
        return;
    }
    console.log('Starting daemon...');
    const args = ['daemon', 'start', '--port', String(DEFAULT_DAEMON_PORT), '--no-detach'];
    const child = spawn(process.argv[0], [process.argv[1], ...args], {
        detached: true,
        stdio: 'ignore',
    });
    child.unref();
    for (let i = 0; i < 10; i++) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        if (await isDaemonRunning()) {
            console.log('Daemon started');
            return;
        }
    }
    throw new Error('Failed to start daemon');
}
