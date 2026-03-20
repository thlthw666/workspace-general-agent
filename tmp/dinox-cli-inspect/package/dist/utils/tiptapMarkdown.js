import { Editor } from '@tiptap/core';
import { Image } from '@tiptap/extension-image';
import { ListItem } from '@tiptap/extension-list';
import { Markdown } from '@tiptap/markdown';
import { StarterKit } from '@tiptap/starter-kit';
import { TableKit } from '@tiptap/extension-table';
import { UniqueID, generateUniqueIds } from '@tiptap/extension-unique-id';
import { DinoxError } from './errors.js';
import { generateId } from './id.js';
const EMPTY_PARAGRAPH = { type: 'paragraph', content: [] };
const CONTENT_PREVIEW_MAX_LENGTH = 400;
const markdownExtension = Markdown.configure({
    markedOptions: {
        gfm: true,
    },
});
const uniqueIdExtension = UniqueID.configure({
    attributeName: 'id',
    types: [
        'heading',
        'paragraph',
        'blockquote',
        'codeBlock',
        'listItem',
        'table',
        'tableRow',
        'tableCell',
        'tableHeader',
    ],
    generateID: () => generateId(),
    updateDocument: false,
});
function ensureLeadingParagraph(content) {
    if (content.length === 0) {
        return [EMPTY_PARAGRAPH];
    }
    if (content[0]?.type === 'paragraph') {
        return content;
    }
    return [EMPTY_PARAGRAPH, ...content];
}
// Tiptap markdown parser may produce listItem that starts with blockquote/list.
// ProseMirror schema requires paragraph as first child (paragraph block*).
const SafeListItem = ListItem.extend({
    parseMarkdown: (token, helpers) => {
        if (token.type !== 'list_item') {
            return [];
        }
        let content = [];
        if (token.tokens && token.tokens.length > 0) {
            const hasParagraphTokens = token.tokens.some((inner) => inner.type === 'paragraph');
            if (hasParagraphTokens) {
                content = helpers.parseChildren(token.tokens);
            }
            else {
                const firstToken = token.tokens[0];
                if (firstToken?.type === 'text' && firstToken.tokens && firstToken.tokens.length > 0) {
                    content = [
                        {
                            type: 'paragraph',
                            content: helpers.parseInline(firstToken.tokens),
                        },
                    ];
                    if (token.tokens.length > 1) {
                        content.push(...helpers.parseChildren(token.tokens.slice(1)));
                    }
                }
                else {
                    content = helpers.parseChildren(token.tokens);
                }
            }
        }
        return {
            type: 'listItem',
            content: ensureLeadingParagraph(content),
        };
    },
});
const tiptapExtensions = [
    StarterKit.configure({ listItem: false }),
    SafeListItem,
    Image,
    TableKit,
    markdownExtension,
    uniqueIdExtension,
];
function sanitizeNode(node) {
    if (!node || typeof node !== 'object') {
        return node;
    }
    const next = { ...node };
    if (Array.isArray(node.content)) {
        next.content = node.content
            .filter((child) => !!child && typeof child === 'object')
            .map((child) => sanitizeNode(child));
    }
    if (next.type === 'listItem') {
        const content = Array.isArray(next.content) ? next.content : [];
        if (content.length === 0) {
            next.content = [EMPTY_PARAGRAPH];
        }
        else if (content[0]?.type !== 'paragraph') {
            next.content = [EMPTY_PARAGRAPH, ...content];
        }
    }
    return next;
}
function normalizeContentText(text) {
    const normalized = (text ?? '').replace(/\r\n/g, '\n');
    const lines = normalized
        .split('\n')
        .map((line) => line.trim())
        .filter(Boolean)
        .filter((line) => !/^\[[^\]]+\]:\s*(?:<)?https?:\/\/\S+/i.test(line))
        .filter((line) => !/^(https?:\/\/|www\.)\S+$/i.test(line));
    const cleaned = lines
        .join(' ')
        .replace(/\[\^[^\]]+\]/g, '')
        .replace(/\[(\d{1,4})\]/g, '')
        .replace(/\bhttps?:\/\/\S+/gi, '')
        .replace(/\bwww\.\S+/gi, '')
        .replace(/\s{2,}/g, ' ')
        .trim();
    if (cleaned.length <= CONTENT_PREVIEW_MAX_LENGTH) {
        return cleaned;
    }
    return cleaned.slice(0, CONTENT_PREVIEW_MAX_LENGTH);
}
export function convertMarkdownToNoteContent(markdown) {
    let editor = null;
    try {
        editor = new Editor({
            editable: false,
            extensions: tiptapExtensions,
            content: markdown,
            contentType: 'markdown',
        });
        const sanitized = sanitizeNode(editor.getJSON());
        const contentJson = generateUniqueIds(sanitized, tiptapExtensions);
        const contentText = normalizeContentText(editor.getText());
        return { contentJson, contentText };
    }
    catch (error) {
        throw new DinoxError('Failed to convert markdown to TipTap JSON', { cause: error });
    }
    finally {
        editor?.destroy();
    }
}
