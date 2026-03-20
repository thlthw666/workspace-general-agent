import type { AbstractPowerSyncDatabase } from '@powersync/common';
export type BoxListItem = {
    id: string;
    name: string;
    description: string;
};
export type AddBoxInput = {
    name: string;
    userId: string;
    description?: string;
    color?: string;
};
export type AddBoxResult = {
    id: string;
    name: string;
    description: string;
    color: string;
    restored: boolean;
};
export declare function listBoxes(db: AbstractPowerSyncDatabase): Promise<BoxListItem[]>;
export declare function addBox(db: AbstractPowerSyncDatabase, input: AddBoxInput): Promise<AddBoxResult>;
