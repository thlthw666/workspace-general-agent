import { DinoxError } from '../../utils/errors.js';
export const NOTE_SEARCH_FIELDS = ['id', 'title', 'summary', 'tags', 'created_at', 'zettel_boxes'];
const NOTE_SEARCH_FIELD_SET = new Set(NOTE_SEARCH_FIELDS);
export function parseNoteSearchFields(value, optionName) {
    if (value === undefined || value === null || value === '') {
        return undefined;
    }
    let rawFields = [];
    if (Array.isArray(value)) {
        rawFields = value.map((item) => String(item).trim());
    }
    else if (typeof value === 'string') {
        rawFields = value
            .split(/[\n,，]/g)
            .map((item) => item.trim());
    }
    else {
        throw new DinoxError(`${optionName} must be a comma-separated string or string array`);
    }
    const normalized = Array.from(new Set(rawFields.filter(Boolean)));
    if (normalized.length === 0) {
        throw new DinoxError(`${optionName} must include at least one field`);
    }
    const invalidField = normalized.find((field) => !NOTE_SEARCH_FIELD_SET.has(field));
    if (invalidField) {
        throw new DinoxError(`${optionName} has unsupported field: ${invalidField}. Allowed: ${NOTE_SEARCH_FIELDS.join(', ')}`);
    }
    return normalized;
}
export function projectNoteSearchFields(notes, fields) {
    if (!fields || fields.length === 0) {
        return notes.map((note) => ({ ...note }));
    }
    return notes.map((note) => {
        const item = {};
        for (const field of fields) {
            item[field] = note[field];
        }
        return item;
    });
}
