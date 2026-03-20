import { homedir } from 'os';
import { join } from 'path';
import { readFileSync, writeFileSync, unlinkSync, existsSync, mkdirSync } from 'fs';
export function getDaemonDir() {
    return join(homedir(), '.dinox', 'daemon');
}
export function getPidFilePath() {
    return join(getDaemonDir(), 'daemon.pid');
}
export function getPortFilePath() {
    return join(getDaemonDir(), 'daemon.port');
}
export function savePid(pid, port) {
    const dir = getDaemonDir();
    if (!existsSync(dir)) {
        mkdirSync(dir, { recursive: true });
    }
    writeFileSync(getPidFilePath(), String(pid));
    writeFileSync(getPortFilePath(), String(port));
}
export function readPid() {
    try {
        const pid = parseInt(readFileSync(getPidFilePath(), 'utf-8').trim());
        const port = parseInt(readFileSync(getPortFilePath(), 'utf-8').trim());
        if (!Number.isFinite(pid) || pid <= 0) {
            return null;
        }
        if (!Number.isFinite(port) || port < 1 || port > 65535) {
            return null;
        }
        return { pid, port };
    }
    catch {
        return null;
    }
}
export function removePid() {
    for (const path of [getPidFilePath(), getPortFilePath()]) {
        try {
            unlinkSync(path);
        }
        catch {
            // Ignore missing files/stale paths.
        }
    }
}
export function isProcessRunning(pid) {
    try {
        process.kill(pid, 0);
        return true;
    }
    catch {
        return false;
    }
}
