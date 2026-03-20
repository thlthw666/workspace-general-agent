import remarkGfm from 'remark-gfm';
import remarkParse from 'remark-parse';
import remarkStringify from 'remark-stringify';
import stripMarkdownPlugin from 'strip-markdown';
import { unified } from 'unified';
const markdownProcessor = unified()
    .use(remarkParse)
    .use(remarkGfm)
    .use(stripMarkdownPlugin)
    .use(remarkStringify);
export function stripMarkdown(markdown) {
    if (!markdown.trim()) {
        return '';
    }
    try {
        const plain = String(markdownProcessor.processSync(markdown).value);
        return normalizeWhitespace(decodeHtmlEntities(plain));
    }
    catch {
        return normalizeWhitespace(markdown);
    }
}
function decodeHtmlEntities(value) {
    return value
        .replace(/&#x([0-9a-f]+);/gi, (_, hex) => String.fromCodePoint(Number.parseInt(hex, 16)))
        .replace(/&#([0-9]+);/g, (_, dec) => String.fromCodePoint(Number.parseInt(dec, 10)))
        .replace(/&amp;/g, '&')
        .replace(/&lt;/g, '<')
        .replace(/&gt;/g, '>')
        .replace(/&quot;/g, '"')
        .replace(/&apos;/g, "'");
}
function normalizeWhitespace(value) {
    return value.replace(/\s+/g, ' ').trim();
}
