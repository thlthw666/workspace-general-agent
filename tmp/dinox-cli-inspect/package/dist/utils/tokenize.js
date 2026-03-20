import { Jieba } from '@node-rs/jieba';
import { dict } from '@node-rs/jieba/dict.js';
let jieba = null;
function ensureJiebaReady() {
    if (jieba) {
        return;
    }
    try {
        jieba = Jieba.withDict(dict);
    }
    catch (error) {
        const message = error instanceof Error ? error.message : String(error);
        throw new Error(`Failed to initialize @node-rs/jieba: ${message}`);
    }
}
function normalizeToken(token) {
    const normalized = token.trim().toLowerCase();
    if (!normalized) {
        return '';
    }
    // Drop pure punctuation tokens.
    if (/^[\p{P}\p{S}]+$/u.test(normalized)) {
        return '';
    }
    return normalized;
}
export function tokenizeWithJieba(text, limit = 500) {
    if (!text || limit <= 0) {
        return [];
    }
    ensureJiebaReady();
    const raw = jieba.cutForSearch(text, false);
    const tokens = [];
    for (const token of raw) {
        const normalized = normalizeToken(token);
        if (!normalized) {
            continue;
        }
        tokens.push(normalized);
        if (tokens.length >= limit) {
            break;
        }
    }
    return tokens;
}
