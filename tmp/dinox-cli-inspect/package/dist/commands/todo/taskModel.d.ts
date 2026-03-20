export type TaskStatusFilter = 'all' | 'completed' | 'uncompleted';
export type TaskTimeDisplayFormat = 'date' | 'datetime' | 'datetime-seconds' | 'time';
export type TaskTimePoint = {
    iso: string;
    displayFormat: TaskTimeDisplayFormat;
};
export type TaskDateRangeFilter = {
    startDate?: Date;
    endDate?: Date;
};
export type TodoTaskSourceRow = {
    id: string | null;
    title?: string | null;
    image_detail: unknown;
    tags: string | null;
    created_at: string | null;
    updated_at: string | null;
};
export type FlattenedTask = {
    noteId: string;
    noteTitle: string;
    taskId: string;
    text: string;
    checked: boolean;
    createdAt: Date;
    createdAtRaw: string | null;
    startTime?: TaskTimePoint;
    dueTime?: TaskTimePoint;
    tags?: string[];
    noteTags?: string[];
    depth: number;
    hasChildren: boolean;
    parentId: string | null;
};
export declare function buildTaskKey(noteId: string, taskId: string): string;
export declare function extractFlattenedTasks(rows: TodoTaskSourceRow[]): FlattenedTask[];
export declare function filterTasksForTodoList(allTasks: FlattenedTask[], query: string, taskStatus: TaskStatusFilter, taskTagFilter: string[], taskDateRange?: TaskDateRangeFilter): FlattenedTask[];
