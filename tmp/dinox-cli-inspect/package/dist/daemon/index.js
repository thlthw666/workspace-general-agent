import { spawn } from 'child_process';
import { DaemonServer } from './server.js';
import { DEFAULT_DAEMON_PORT } from './types.js';
import { readPid, isProcessRunning, removePid } from './pid.js';
import { isDaemonRunning } from './client.js';
import { getPackageVersion } from '../utils/version.js';
import { DinoxError } from '../utils/errors.js';
const DAEMON_STOP_POLL_INTERVAL_MS = 100;
const DAEMON_STOP_TIMEOUT_MS = 5_000;
function parsePort(value) {
    if (value === undefined || value === null || value === '') {
        return DEFAULT_DAEMON_PORT;
    }
    if (typeof value !== 'string') {
        throw new DinoxError('--port must be a valid port number');
    }
    const trimmed = value.trim();
    if (!/^\d+$/.test(trimmed)) {
        throw new DinoxError('--port must be a valid port number');
    }
    const parsed = Number(trimmed);
    if (!Number.isFinite(parsed) || parsed < 1 || parsed > 65535) {
        throw new DinoxError('--port must be between 1 and 65535');
    }
    return Math.trunc(parsed);
}
async function waitForProcessExit(pid, timeoutMs) {
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
        if (!isProcessRunning(pid)) {
            return true;
        }
        await new Promise((resolve) => setTimeout(resolve, DAEMON_STOP_POLL_INTERVAL_MS));
    }
    return !isProcessRunning(pid);
}
async function startDaemon(port, detached = true) {
    if (await isDaemonRunning()) {
        console.log('Daemon is already running');
        return;
    }
    if (detached) {
        const args = ['daemon', 'start', '--port', String(port), '--no-detach'];
        const child = spawn(process.argv[0], [process.argv[1], ...args], {
            detached: true,
            stdio: 'ignore',
        });
        child.unref();
        await new Promise((resolve) => setTimeout(resolve, 1000));
        if (await isDaemonRunning()) {
            console.log(`Daemon started on port ${port}`);
        }
        else {
            console.error('Failed to start daemon');
        }
    }
    else {
        console.log(`Starting daemon on port ${port}...`);
        const server = new DaemonServer();
        await server.initialize();
        await server.start(port);
        console.log(`Daemon running on port ${port} (PID: ${process.pid})`);
        process.on('SIGINT', async () => {
            console.log('\nStopping daemon...');
            await server.stop();
            process.exit(0);
        });
        process.on('SIGTERM', async () => {
            await server.stop();
            process.exit(0);
        });
    }
}
async function stopDaemon() {
    const pidInfo = readPid();
    if (!pidInfo) {
        console.log('Daemon is not running');
        return;
    }
    if (!isProcessRunning(pidInfo.pid)) {
        console.log('Daemon is not running (stale PID file)');
        removePid();
        return;
    }
    try {
        process.kill(pidInfo.pid, 'SIGTERM');
    }
    catch (error) {
        throw new DinoxError(`Failed to stop daemon: ${error.message}`);
    }
    const stopped = await waitForProcessExit(pidInfo.pid, DAEMON_STOP_TIMEOUT_MS);
    if (!stopped) {
        throw new DinoxError(`Daemon did not stop within ${DAEMON_STOP_TIMEOUT_MS}ms. Try stopping it manually and rerun \`dino daemon status\`.`);
    }
    removePid();
    console.log('Daemon stopped');
}
async function daemonStatus() {
    const pidInfo = readPid();
    if (!pidInfo) {
        console.log('Status: Not running');
        return;
    }
    const running = await isDaemonRunning();
    if (running) {
        console.log('Status: Running');
        console.log(`PID: ${pidInfo.pid}`);
        console.log(`Port: ${pidInfo.port}`);
        console.log(`Version: ${getPackageVersion()}`);
    }
    else {
        console.log('Status: Not running (stale PID file)');
        removePid();
    }
}
export function registerDaemonCommands(program) {
    const daemon = program.command('daemon').description('Manage daemon process');
    daemon
        .command('start')
        .description('Start daemon process')
        .option('--port <number>', 'daemon port', String(DEFAULT_DAEMON_PORT))
        .option('--no-detach', 'run in foreground (for debugging)')
        .action(async (options) => {
        const port = parsePort(options.port);
        await startDaemon(port, options.detach !== false);
    });
    daemon
        .command('stop')
        .description('Stop daemon process')
        .action(async () => {
        await stopDaemon();
    });
    daemon
        .command('status')
        .description('Show daemon status')
        .action(async () => {
        await daemonStatus();
    });
    daemon
        .command('restart')
        .description('Restart daemon process')
        .option('--port <number>', 'daemon port', String(DEFAULT_DAEMON_PORT))
        .action(async (options) => {
        await stopDaemon();
        await new Promise((resolve) => setTimeout(resolve, 1000));
        await startDaemon(parsePort(options.port));
    });
    daemon.action((_options, command) => {
        command.outputHelp();
    });
}
