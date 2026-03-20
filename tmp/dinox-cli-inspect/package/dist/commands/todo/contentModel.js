import { DinoxError } from '../../utils/errors.js';
import { generateId } from '../../utils/id.js';
import { stripMarkdown } from '../../utils/text.js';
const CONTENT_TEXT_PREVIEW_LIMIT = 300;
const DEFAULT_TITLE_PREFIX = '待办清单';
export function parseTiptapDocFromDb(rawContentJson) {
    const raw = (rawContentJson ?? '').trim();
    if (!raw) {
        throw new DinoxError('Invalid note content_json: empty value');
    }
    let parsed;
    try {
        parsed = JSON.parse(raw);
    }
    catch (error) {
        throw new DinoxError('Invalid note content_json: malformed JSON', { cause: error });
    }
    return assertTiptapDoc(parsed);
}
export function createTodoDocFromTasks(taskTexts) {
    const tasks = buildTaskItemNodes(taskTexts);
    return {
        type: 'doc',
        content: [
            {
                type: 'taskList',
                content: tasks,
            },
        ],
    };
}
export function appendTasksToDoc(doc, taskTexts) {
    const nextDoc = cloneJson(doc);
    const tasks = buildTaskItemNodes(taskTexts);
    const content = ensureDocContentArray(nextDoc);
    const lastIndex = content.length - 1;
    const lastNode = lastIndex >= 0 ? content[lastIndex] : null;
    if (isTaskListNode(lastNode)) {
        const listContent = ensureNodeContentArray(lastNode);
        listContent.push(...tasks);
        return nextDoc;
    }
    content.push({
        type: 'taskList',
        content: tasks,
    });
    return nextDoc;
}
export function deriveImageDetailFromContentJson(doc) {
    const root = assertTiptapDoc(doc);
    const rootContent = ensureNodeContentArray(root);
    const result = [];
    const nodeStack = [];
    const insideTaskStack = [];
    for (let index = rootContent.length - 1; index >= 0; index -= 1) {
        nodeStack.push(rootContent[index]);
        insideTaskStack.push(false);
    }
    while (nodeStack.length > 0) {
        const current = nodeStack.pop();
        const insideTaskItem = insideTaskStack.pop() ?? false;
        if (!current || typeof current !== 'object') {
            continue;
        }
        const node = current;
        const type = typeof node.type === 'string' ? node.type : '';
        const content = Array.isArray(node.content) ? node.content : [];
        if (type === 'taskItem' && !insideTaskItem) {
            result.push(normalizeTaskItemNode(node));
        }
        const nextInsideTaskItem = insideTaskItem || type === 'taskItem';
        for (let index = content.length - 1; index >= 0; index -= 1) {
            nodeStack.push(content[index]);
            insideTaskStack.push(nextInsideTaskItem);
        }
    }
    return result;
}
export function buildAppendMarkdown(existingMarkdown, taskTexts) {
    const trimmed = (existingMarkdown ?? '').trimEnd();
    const taskBlock = buildTaskMarkdown(taskTexts);
    if (!trimmed) {
        return taskBlock;
    }
    return `${trimmed}\n\n${taskBlock}`;
}
export function buildCreateMarkdown(taskTexts) {
    return buildTaskMarkdown(taskTexts);
}
export function buildContentTextPreview(contentMd) {
    const plain = stripMarkdown(contentMd);
    const chars = Array.from(plain);
    if (chars.length <= CONTENT_TEXT_PREVIEW_LIMIT) {
        return plain;
    }
    return chars.slice(0, CONTENT_TEXT_PREVIEW_LIMIT).join('');
}
export function buildSummaryTitle(taskTexts) {
    const count = taskTexts.length;
    const keywords = taskTexts
        .slice(0, 2)
        .map((task) => task.trim())
        .filter(Boolean)
        .map((task) => truncateChars(task, 12))
        .join('、');
    if (!keywords) {
        return `${DEFAULT_TITLE_PREFIX}（${count}项）`;
    }
    const base = `${DEFAULT_TITLE_PREFIX}（${count}项）：${keywords}`;
    return truncateChars(base, 60);
}
export function normalizeTaskTexts(values) {
    const normalized = values
        .map((value) => value.replace(/\s+/g, ' ').trim())
        .filter((value) => value.length > 0);
    if (normalized.length === 0) {
        throw new DinoxError('At least one non-empty task is required');
    }
    return normalized;
}
export function applyTaskCheckedStatus(doc, taskId, checked) {
    const normalizedTaskId = taskId.trim();
    if (!normalizedTaskId) {
        throw new DinoxError('taskId is required');
    }
    const nextDoc = cloneJson(assertTiptapDoc(doc));
    const taskOrder = [];
    const matchedIndices = [];
    let changedCount = 0;
    const visitNode = (value) => {
        if (!value || typeof value !== 'object') {
            return;
        }
        const node = value;
        const type = typeof node.type === 'string' ? node.type : '';
        if (type === 'taskItem') {
            const currentTaskId = resolveTaskId(node);
            if (currentTaskId) {
                const currentIndex = taskOrder.length;
                taskOrder.push(currentTaskId);
                if (currentTaskId === normalizedTaskId) {
                    matchedIndices.push(currentIndex);
                    const attrs = ensureNodeAttrs(node);
                    const previousChecked = normalizeChecked(node.checked) ?? normalizeChecked(attrs.checked) ?? false;
                    if (previousChecked !== checked) {
                        changedCount += 1;
                    }
                    node.id = currentTaskId;
                    node.checked = checked;
                    attrs.id = currentTaskId;
                    attrs.checked = checked;
                }
            }
        }
        const content = Array.isArray(node.content) ? node.content : [];
        for (const child of content) {
            visitNode(child);
        }
    };
    visitNode(nextDoc);
    return {
        nextDoc,
        taskOrder,
        matchedIndices,
        changedCount,
    };
}
export function patchTaskMarkdownByOrder(contentMd, taskOrder, matchedIndices, checked) {
    if (taskOrder.length === 0 || matchedIndices.length === 0) {
        return contentMd ?? '';
    }
    const markdown = contentMd ?? '';
    if (!markdown.trim()) {
        throw new DinoxError('Cannot update task markdown: note has task entries in content_json but empty content_md.');
    }
    const lines = markdown.split('\n');
    const checklistLineIndexes = [];
    for (let index = 0; index < lines.length; index += 1) {
        if (TASK_MARKDOWN_LINE_RE.test(lines[index] ?? '')) {
            checklistLineIndexes.push(index);
        }
    }
    if (checklistLineIndexes.length !== taskOrder.length) {
        throw new DinoxError(`Cannot update task markdown: checklist line count (${checklistLineIndexes.length}) does not match content_json task count (${taskOrder.length}).`);
    }
    for (const matchedIndex of matchedIndices) {
        const lineIndex = checklistLineIndexes[matchedIndex];
        if (lineIndex === undefined) {
            throw new DinoxError('Cannot update task markdown: task index is out of range.');
        }
        lines[lineIndex] = patchChecklistLine(lines[lineIndex] ?? '', checked);
    }
    return lines.join('\n');
}
function buildTaskItemNodes(taskTexts) {
    const normalizedTasks = normalizeTaskTexts(taskTexts);
    return normalizedTasks.map((text) => {
        const taskId = generateId();
        return {
            type: 'taskItem',
            id: taskId,
            checked: false,
            attrs: {
                id: taskId,
                checked: false,
            },
            content: [
                {
                    type: 'paragraph',
                    content: [
                        {
                            type: 'text',
                            text,
                        },
                    ],
                },
            ],
        };
    });
}
function buildTaskMarkdown(taskTexts) {
    const normalizedTasks = normalizeTaskTexts(taskTexts);
    return normalizedTasks.map((task) => `- [ ] ${task}`).join('\n');
}
function assertTiptapDoc(value) {
    if (!value || typeof value !== 'object') {
        throw new DinoxError('Invalid note content_json: expected object');
    }
    const doc = value;
    if (doc.type !== 'doc') {
        throw new DinoxError('Invalid note content_json: root.type must be "doc"');
    }
    if (!Array.isArray(doc.content)) {
        throw new DinoxError('Invalid note content_json: root.content must be an array');
    }
    return doc;
}
function ensureDocContentArray(doc) {
    const content = doc.content;
    if (Array.isArray(content)) {
        return content;
    }
    doc.content = [];
    return doc.content;
}
function ensureNodeContentArray(node) {
    const content = node.content;
    if (Array.isArray(content)) {
        return content;
    }
    node.content = [];
    return node.content;
}
function isTaskListNode(node) {
    return Boolean(node && typeof node === 'object' && node.type === 'taskList');
}
function ensureNodeAttrs(node) {
    if (!isObject(node.attrs)) {
        node.attrs = {};
    }
    return node.attrs;
}
function resolveTaskId(node) {
    const nodeId = normalizeString(node.id);
    if (nodeId) {
        return nodeId;
    }
    const attrs = isObject(node.attrs) ? node.attrs : null;
    const attrsId = normalizeString(attrs?.id);
    return attrsId;
}
function normalizeTaskItemNode(node) {
    const attrsSource = isObject(node.attrs) ? node.attrs : {};
    const nodeId = normalizeString(node.id);
    const attrsId = normalizeString(attrsSource.id);
    const taskId = nodeId || attrsId || generateId();
    const checked = normalizeChecked(node.checked) ?? normalizeChecked(attrsSource.checked) ?? false;
    return {
        type: 'taskItem',
        id: taskId,
        checked,
        attrs: {
            ...attrsSource,
            id: taskId,
            checked,
        },
        content: Array.isArray(node.content) ? cloneJson(node.content) : [],
    };
}
function normalizeChecked(value) {
    if (value === true)
        return true;
    if (value === false)
        return false;
    if (value === 'true')
        return true;
    if (value === 'false')
        return false;
    return undefined;
}
function normalizeString(value) {
    if (typeof value !== 'string') {
        return '';
    }
    return value.trim();
}
function truncateChars(value, limit) {
    const chars = Array.from(value);
    if (chars.length <= limit) {
        return value;
    }
    return chars.slice(0, limit).join('');
}
function isObject(value) {
    return Boolean(value && typeof value === 'object');
}
function cloneJson(value) {
    return JSON.parse(JSON.stringify(value));
}
function patchChecklistLine(line, checked) {
    return line.replace(TASK_MARKDOWN_LINE_RE, (_, prefix, suffix) => {
        return `${prefix}${checked ? 'x' : ' '}${suffix}`;
    });
}
const TASK_MARKDOWN_LINE_RE = /^(\s*[-*+]\s+\[)[ xX](\].*)$/;
