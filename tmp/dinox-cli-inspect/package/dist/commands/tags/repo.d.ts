import type { AbstractPowerSyncDatabase } from '@powersync/common';
export type AddTagInput = {
    name: string;
    userId: string;
    emoji?: string;
};
export type AddTagResult = {
    id: string;
    tag: string;
    createdNodes: number;
    restoredNodes: number;
};
export declare function listTags(db: AbstractPowerSyncDatabase): Promise<string[]>;
export declare function addTag(db: AbstractPowerSyncDatabase, input: AddTagInput): Promise<AddTagResult>;
