import { startMCPServer } from './server.js';
import { mcpTools } from './tools.js';
import { isLoopbackHost, resolveMCPAuthToken } from './auth.js';
import { DEFAULT_MCP_PORT } from './types.js';
import { DinoxError } from '../../utils/errors.js';
function parsePort(value) {
    if (value === undefined || value === null || value === '') {
        return DEFAULT_MCP_PORT;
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
function parseHost(value) {
    if (value === undefined || value === null || value === '') {
        return '127.0.0.1';
    }
    if (typeof value !== 'string') {
        throw new DinoxError('--host must be a valid hostname or IP address');
    }
    const trimmed = value.trim();
    if (!trimmed) {
        throw new DinoxError('--host must be a valid hostname or IP address');
    }
    return trimmed;
}
export function registerMCPCommands(program) {
    const mcp = program.command('mcp').description('MCP (Model Context Protocol) server');
    mcp
        .command('serve')
        .description('Start MCP server for AI agent integration')
        .option('--host <string>', 'bind address (default: 127.0.0.1)')
        .option('--port <number>', `server port (default: ${DEFAULT_MCP_PORT})`)
        .option('--token <string>', 'auth token (or DINOX_MCP_TOKEN env var)')
        .action(async (options) => {
        const port = parsePort(options.port);
        const host = parseHost(options.host);
        const token = resolveMCPAuthToken(options.token);
        const loopback = isLoopbackHost(host);
        if (!loopback && !token) {
            throw new DinoxError('--token (or DINOX_MCP_TOKEN) is required when --host is non-loopback');
        }
        console.log('Starting Dinox MCP server...');
        console.log(`Host: ${host}`);
        console.log(`Port: ${port}`);
        console.log(`Auth: ${token ? 'enabled' : 'disabled (loopback only)'}`);
        console.log('Protocol: Model Context Protocol (MCP)');
        if (!loopback) {
            console.log('warning: binding to a non-loopback host may expose your local data; use firewall/auth as needed');
        }
        console.log('');
        console.log('Available tools:');
        for (const tool of mcpTools) {
            console.log(`  - ${tool.name}`);
        }
        console.log('');
        const { server, mcpServer } = await startMCPServer(port, host, token);
        let shuttingDown = false;
        const shutdown = async () => {
            if (shuttingDown)
                return;
            shuttingDown = true;
            await new Promise((resolve) => server.close(() => resolve()));
            await mcpServer.close();
        };
        process.on('SIGINT', () => {
            void shutdown().finally(() => process.exit(0));
        });
        process.on('SIGTERM', () => {
            void shutdown().finally(() => process.exit(0));
        });
    });
    mcp.action((_options, command) => {
        command.outputHelp();
    });
}
