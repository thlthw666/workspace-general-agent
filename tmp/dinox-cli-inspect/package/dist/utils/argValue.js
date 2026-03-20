import fs from 'node:fs/promises';
import { DinoxError } from './errors.js';
export async function readStringOrFile(value) {
    if (!value.startsWith('@')) {
        return value;
    }
    const filePath = value.slice(1);
    if (!filePath) {
        throw new DinoxError('Invalid @file syntax: expected @<path>');
    }
    try {
        return await fs.readFile(filePath, 'utf8');
    }
    catch (error) {
        throw new DinoxError(`Failed to read file: ${filePath}`, { cause: error });
    }
}
