import type { IncomingMessage, Server } from 'node:http';
type JsonRpcId = string | number | null;
type MCPRequest = {
    jsonrpc: '2.0';
    id?: JsonRpcId;
    method: string;
    params?: any;
};
type MCPResponse = {
    jsonrpc: '2.0';
    id: JsonRpcId;
    result?: any;
    error?: {
        code: number;
        message: string;
    };
};
export declare class MCPServer {
    private db;
    initialize(): Promise<void>;
    handleRequest(req: MCPRequest): Promise<MCPResponse | null>;
    private handleInitialize;
    private handleToolsList;
    private handleToolsCall;
    close(): Promise<void>;
}
export declare function startMCPServer(port?: number, host?: string, authToken?: string): Promise<{
    server: Server<typeof IncomingMessage, typeof import("http").ServerResponse>;
    mcpServer: MCPServer;
}>;
export {};
