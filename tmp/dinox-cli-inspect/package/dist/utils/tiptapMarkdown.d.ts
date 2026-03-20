import { type JSONContent } from '@tiptap/core';
export type MarkdownConversion = {
    contentJson: JSONContent;
    contentText: string;
};
export declare function convertMarkdownToNoteContent(markdown: string): MarkdownConversion;
