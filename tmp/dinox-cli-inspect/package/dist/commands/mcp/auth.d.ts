import type { IncomingHttpHeaders } from 'node:http';
export declare function isLoopbackHost(host: string): boolean;
export declare function resolveMCPAuthToken(tokenOption: unknown, envToken?: string | undefined): string | undefined;
export declare function isAuthorizedMCPRequest(headers: IncomingHttpHeaders, expectedToken?: string): boolean;
