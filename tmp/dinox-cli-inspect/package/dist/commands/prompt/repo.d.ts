import type { AbstractPowerSyncDatabase } from '@powersync/common';
export type PromptListItem = {
    name: string;
    cmd: string;
};
export type AddPromptInput = {
    name: string;
    cmd: string;
    userId: string;
};
export type AddPromptResult = {
    id: string;
    name: string;
    cmd: string;
    restored: boolean;
};
export declare function listPrompts(db: AbstractPowerSyncDatabase): Promise<PromptListItem[]>;
export declare function addPrompt(db: AbstractPowerSyncDatabase, input: AddPromptInput): Promise<AddPromptResult>;
