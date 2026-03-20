import type { DinoxConfig, ResolvedDinoxConfig } from '../config/types.js';
export type AuthIdentity = {
    userId: string;
    username: string | null;
    email: string | null;
    syncedAt: string;
};
export declare function fetchUserInfoWithAuthorization(input: {
    authorization: string;
    config: ResolvedDinoxConfig;
    timeoutMs?: number;
    signal?: AbortSignal;
}): Promise<AuthIdentity>;
export declare function refreshAndPersistAuthIdentity(rawConfig: DinoxConfig, resolvedConfig: ResolvedDinoxConfig): Promise<AuthIdentity>;
export declare function resolveAuthIdentity(rawConfig: DinoxConfig, resolvedConfig: ResolvedDinoxConfig): Promise<AuthIdentity>;
