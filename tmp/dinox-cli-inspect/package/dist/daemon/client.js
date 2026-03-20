import { request as httpRequest } from 'node:http';
import { DEFAULT_DAEMON_PORT } from './types.js';
import { readPid } from './pid.js';
const DEFAULT_DAEMON_REQUEST_TIMEOUT_MS = 2_000;
const MAX_DAEMON_RESPONSE_BYTES = 5 * 1024 * 1024;
export async function sendDaemonRequest(method, params) {
    const pidInfo = readPid();
    const port = pidInfo?.port || DEFAULT_DAEMON_PORT;
    const request = {
        id: Date.now().toString(),
        method,
        params,
    };
    return new Promise((resolve, reject) => {
        let settled = false;
        const finalize = (error, value) => {
            if (settled)
                return;
            settled = true;
            if (error) {
                reject(error);
                return;
            }
            resolve(value);
        };
        const data = JSON.stringify(request);
        const options = {
            hostname: '127.0.0.1',
            port,
            path: '/',
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Content-Length': Buffer.byteLength(data),
            },
            timeout: DEFAULT_DAEMON_REQUEST_TIMEOUT_MS,
        };
        const req = httpRequest(options, (res) => {
            const statusCode = res.statusCode ?? 0;
            const chunks = [];
            let totalBytes = 0;
            res.on('data', (chunk) => {
                totalBytes += chunk.length;
                if (totalBytes > MAX_DAEMON_RESPONSE_BYTES) {
                    req.destroy(new Error('Daemon response too large'));
                    return;
                }
                chunks.push(chunk);
            });
            res.on('end', () => {
                try {
                    const body = Buffer.concat(chunks).toString('utf-8');
                    if (statusCode < 200 || statusCode >= 300) {
                        finalize(new Error(`Daemon request failed (HTTP ${statusCode || 'unknown'}): ${body || '(empty)'}`));
                        return;
                    }
                    const response = JSON.parse(body);
                    if (response.ok) {
                        finalize(undefined, response.result);
                    }
                    else {
                        finalize(new Error(response.error || 'Unknown error'));
                    }
                }
                catch (error) {
                    finalize(error);
                }
            });
        });
        req.on('timeout', () => {
            req.destroy(new Error('Daemon request timed out'));
        });
        req.on('error', (error) => finalize(error));
        req.write(data);
        req.end();
    });
}
export async function isDaemonRunning() {
    try {
        await sendDaemonRequest('ping');
        return true;
    }
    catch {
        return false;
    }
}
