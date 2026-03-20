import { createServer } from 'http';
import { loadConfig } from '../config/store.js';
import { resolveConfig } from '../config/resolve.js';
import { connectPowerSync, waitForIdleDataFlow } from '../powersync/runtime.js';
import { searchNotes, getNoteDetails } from '../commands/notes/repo.js';
import { getBacklinks, getGraphStats, getOutlinks, getRelatedNotes } from '../commands/graph/repo.js';
import { searchTodoTasks } from '../commands/todo/repo.js';
import { savePid, removePid } from './pid.js';
import { getPackageVersion } from '../utils/version.js';
const MAX_DAEMON_REQUEST_BYTES = 1 * 1024 * 1024;
async function readJsonBody(req) {
    return new Promise((resolve, reject) => {
        const chunks = [];
        let totalBytes = 0;
        req.on('data', (chunk) => {
            totalBytes += chunk.length;
            if (totalBytes > MAX_DAEMON_REQUEST_BYTES) {
                req.destroy(new Error('Request body too large'));
                return;
            }
            chunks.push(chunk);
        });
        req.on('end', () => {
            try {
                const body = Buffer.concat(chunks).toString('utf-8');
                resolve(JSON.parse(body));
            }
            catch (error) {
                reject(error);
            }
        });
        req.on('error', reject);
    });
}
export class DaemonServer {
    db = null;
    server = null;
    startTime = Date.now();
    async initialize() {
        const config = resolveConfig(await loadConfig());
        const { db } = await connectPowerSync({ config, offline: false, timeoutMs: config.sync.timeoutMs });
        this.db = db;
        setInterval(async () => {
            if (this.db) {
                await waitForIdleDataFlow(this.db, 5000).catch(() => { });
            }
        }, 30000);
    }
    async handleRequest(req) {
        try {
            if (!this.db) {
                throw new Error('Database not initialized');
            }
            const { method, params } = req;
            switch (method) {
                case 'ping':
                    return { id: req.id, ok: true, result: { uptime: Date.now() - this.startTime, version: getPackageVersion() } };
                case 'note.search':
                    const notes = await searchNotes(this.db, params.query || '', {
                        includeDeleted: params.includeDeleted || false,
                        tagsExpression: params.tags,
                        createdAtFrom: params.from,
                        createdAtTo: params.to,
                    });
                    return { id: req.id, ok: true, result: notes };
                case 'note.get':
                    const noteDetails = await getNoteDetails(this.db, [params.id]);
                    return { id: req.id, ok: true, result: noteDetails[0] || null };
                case 'graph.backlinks':
                    const backlinks = await getBacklinks(this.db, params.id);
                    return { id: req.id, ok: true, result: backlinks };
                case 'graph.outlinks':
                    const outlinks = await getOutlinks(this.db, params.id);
                    return { id: req.id, ok: true, result: outlinks };
                case 'graph.related':
                    const related = await getRelatedNotes(this.db, params.id, params.depth || 2);
                    return { id: req.id, ok: true, result: related };
                case 'graph.stats':
                    const graphStats = await getGraphStats(this.db);
                    return { id: req.id, ok: true, result: graphStats };
                case 'todo.search':
                    const todos = await searchTodoTasks(this.db, params.query || '', {
                        includeDeleted: false,
                        taskStatus: params.status || 'all',
                        taskTagFilter: params.tags || [],
                        limit: params.limit || 50,
                        scanLimit: params.scanLimit || 200,
                    });
                    return { id: req.id, ok: true, result: todos };
                default:
                    throw new Error(`Unknown method: ${method}`);
            }
        }
        catch (error) {
            return { id: req.id, ok: false, error: error.message };
        }
    }
    async start(port) {
        this.server = createServer(async (req, res) => {
            if (req.method === 'POST') {
                try {
                    const daemonReq = await readJsonBody(req);
                    const daemonRes = await this.handleRequest(daemonReq);
                    res.writeHead(200, { 'Content-Type': 'application/json' });
                    res.end(JSON.stringify(daemonRes));
                }
                catch (error) {
                    const message = error instanceof Error ? error.message : String(error);
                    const statusCode = message.includes('too large') ? 413 : 400;
                    res.writeHead(statusCode, { 'Content-Type': 'application/json' });
                    res.end(JSON.stringify({ ok: false, error: message }));
                }
            }
            else {
                res.writeHead(405);
                res.end();
            }
        });
        this.server.headersTimeout = 5_000;
        this.server.requestTimeout = 10_000;
        await new Promise((resolve, reject) => {
            if (!this.server) {
                reject(new Error('Server not initialized'));
                return;
            }
            this.server.once('error', reject);
            this.server.listen(port, '127.0.0.1', () => resolve());
        });
        savePid(process.pid, port);
    }
    async stop() {
        if (this.server) {
            await new Promise((resolve) => this.server?.close(() => resolve()));
        }
        if (this.db) {
            await this.db.close().catch(() => { });
        }
        removePid();
    }
}
