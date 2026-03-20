export type MCPTool = {
    name: string;
    description: string;
    inputSchema: {
        type: 'object';
        properties: Record<string, any>;
        required?: string[];
    };
};
export type MCPResource = {
    uri: string;
    name: string;
    description?: string;
    mimeType?: string;
};
export type MCPServerInfo = {
    name: string;
    version: string;
};
export type MCPInitializeResult = {
    protocolVersion: string;
    capabilities: {
        tools?: Record<string, never>;
        resources?: Record<string, never>;
    };
    serverInfo: MCPServerInfo;
};
export declare const DEFAULT_MCP_PORT = 45137;
