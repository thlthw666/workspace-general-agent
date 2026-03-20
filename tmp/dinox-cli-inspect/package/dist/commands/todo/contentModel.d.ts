type JsonRecord = Record<string, unknown>;
type TodoTaskItemNode = {
    type: 'taskItem';
    id: string;
    checked: boolean;
    attrs: {
        id: string;
        checked: boolean;
        [key: string]: unknown;
    };
    content: unknown[];
};
export type ApplyTaskCheckedStatusResult = {
    nextDoc: JsonRecord;
    taskOrder: string[];
    matchedIndices: number[];
    changedCount: number;
};
export declare function parseTiptapDocFromDb(rawContentJson: string | null): JsonRecord;
export declare function createTodoDocFromTasks(taskTexts: string[]): JsonRecord;
export declare function appendTasksToDoc(doc: JsonRecord, taskTexts: string[]): JsonRecord;
export declare function deriveImageDetailFromContentJson(doc: JsonRecord): TodoTaskItemNode[];
export declare function buildAppendMarkdown(existingMarkdown: string | null, taskTexts: string[]): string;
export declare function buildCreateMarkdown(taskTexts: string[]): string;
export declare function buildContentTextPreview(contentMd: string): string;
export declare function buildSummaryTitle(taskTexts: string[]): string;
export declare function normalizeTaskTexts(values: string[]): string[];
export declare function applyTaskCheckedStatus(doc: JsonRecord, taskId: string, checked: boolean): ApplyTaskCheckedStatusResult;
export declare function patchTaskMarkdownByOrder(contentMd: string | null, taskOrder: string[], matchedIndices: number[], checked: boolean): string;
export {};
