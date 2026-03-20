import type { AbstractPowerSyncDatabase } from '@powersync/common';
import { type TaskDateRangeFilter, type TaskStatusFilter, type TaskTimePoint } from './taskModel.js';
export type SearchTodoOptions = {
    includeDeleted: boolean;
    taskStatus: TaskStatusFilter;
    taskTagFilter: string[];
    taskDateRange?: TaskDateRangeFilter;
    limit: number;
    scanLimit: number;
};
export type AppendTodoTasksOptions = {
    noteId?: string;
    taskTexts: string[];
};
export type AppendTodoTasksResult = {
    note_id: string;
    title: string;
    appended_count: number;
    source: 'explicit' | 'latest_non_empty_image_detail';
};
export type CreateTodoNoteOptions = {
    title?: string;
    taskTexts: string[];
    userId: string;
};
export type CreateTodoNoteResult = {
    note_id: string;
    title: string;
    created_count: number;
};
export type UpdateTodoTaskStatusOptions = {
    taskId: string;
    checked: boolean;
};
export type UpdateTodoTaskStatusResult = {
    note_id: string;
    task_id: string;
    checked: boolean;
    updated: boolean;
    title: string;
};
export type SearchedTodo = {
    task_key: string;
    note_id: string;
    note_title: string;
    task_id: string;
    text: string;
    checked: boolean;
    status: 'completed' | 'uncompleted';
    created_at: string | null;
    depth: number;
    has_children: boolean;
    parent_id: string | null;
    tags: string[];
    note_tags: string[];
    start_time?: TaskTimePoint;
    due_time?: TaskTimePoint;
};
export type SearchedTodoResponse = {
    meta: {
        query: string;
        returned_count: number;
        total_count: number;
        matched_note_count: number;
        limit: number;
        scan_limit: number;
        truncated: boolean;
        applied_filters: {
            status: TaskStatusFilter;
            tags: string[];
            include_deleted: boolean;
            date_range: {
                from: string | null;
                to: string | null;
            } | null;
        };
    };
    tasks: SearchedTodo[];
};
export type { TaskDateRangeFilter, TaskStatusFilter } from './taskModel.js';
export { normalizeTaskTexts } from './contentModel.js';
export declare function searchTodoTasks(db: AbstractPowerSyncDatabase, query: string, options: SearchTodoOptions): Promise<SearchedTodoResponse>;
export declare function appendTodoTasks(db: AbstractPowerSyncDatabase, options: AppendTodoTasksOptions): Promise<AppendTodoTasksResult>;
export declare function createTodoNote(db: AbstractPowerSyncDatabase, options: CreateTodoNoteOptions): Promise<CreateTodoNoteResult>;
export declare function updateTodoTaskStatus(db: AbstractPowerSyncDatabase, options: UpdateTodoTaskStatusOptions): Promise<UpdateTodoTaskStatusResult>;
