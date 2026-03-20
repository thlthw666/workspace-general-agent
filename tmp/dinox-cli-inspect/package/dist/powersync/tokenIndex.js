import crypto from 'node:crypto';
import { nowIsoUtc } from '../utils/time.js';
import { stripMarkdown } from '../utils/text.js';
import { tokenizeWithJieba } from '../utils/tokenize.js';
const INDEX_STATE_ID = 'c_note';
const NOTE_LOCAL_FTS_TABLE = 'note_local_fts';
const DEFAULT_BATCH_SIZE = 300;
export async function syncNoteTokenIndex(db, options) {
    const batchSize = Math.max(1, Math.trunc(options?.batchSize ?? DEFAULT_BATCH_SIZE));
    const nowIso = options?.nowIso ?? nowIsoUtc;
    const tokenize = options?.tokenize ?? tokenizeWithJieba;
    await ensureFtsTable(db);
    const state = await ensureIndexState(db, nowIso);
    let cursorUpdatedAt = state.cursor_updated_at ?? '';
    let cursorId = state.cursor_id ?? '';
    const result = {
        scanned: 0,
        reindexed: 0,
        skipped: 0,
        removed: 0,
        ftsRowsUpserted: 0,
        cursor: {
            updatedAt: cursorUpdatedAt,
            id: cursorId,
        },
    };
    while (true) {
        const rows = await db.getAll(`
      SELECT
        id,
        title,
        content_md,
        content_text,
        tags,
        created_at,
        updated_at,
        is_del,
        version
      FROM c_note
      WHERE
        COALESCE(updated_at, created_at, '') > ?
        OR (
          COALESCE(updated_at, created_at, '') = ?
          AND id > ?
        )
      ORDER BY COALESCE(updated_at, created_at, '') ASC, id ASC
      LIMIT ?
      `, [cursorUpdatedAt, cursorUpdatedAt, cursorId, batchSize]);
        if (rows.length === 0) {
            break;
        }
        for (const row of rows) {
            result.scanned += 1;
            const sortKey = noteSortKey(row);
            const bodySource = selectIndexBodyText(row);
            const sourceHash = createSourceHash(row, bodySource);
            const meta = await db.getOptional(`
        SELECT source_hash
        FROM note_local_index_meta
        WHERE id = ?
        `, [row.id]);
            if (meta?.source_hash === sourceHash) {
                result.skipped += 1;
            }
            else {
                const changed = await reindexOneNoteFts(db, row, sourceHash, bodySource, nowIso, tokenize);
                if (changed.upserted) {
                    result.reindexed += 1;
                    result.ftsRowsUpserted += 1;
                }
                else {
                    result.removed += 1;
                }
            }
            cursorUpdatedAt = sortKey;
            cursorId = row.id;
        }
        await db.execute(`
      UPDATE note_local_index_state
      SET cursor_updated_at = ?, cursor_id = ?, updated_at = ?
      WHERE id = ?
      `, [cursorUpdatedAt, cursorId, nowIso(), INDEX_STATE_ID]);
    }
    result.cursor = {
        updatedAt: cursorUpdatedAt,
        id: cursorId,
    };
    return result;
}
async function ensureFtsTable(db) {
    try {
        await db.execute(`
      CREATE VIRTUAL TABLE IF NOT EXISTS ${NOTE_LOCAL_FTS_TABLE}
      USING fts5(
        note_id UNINDEXED,
        title,
        tags,
        body,
        tokenize = 'unicode61'
      )
      `, []);
    }
    catch (error) {
        const message = error instanceof Error ? error.message : String(error);
        throw new Error(`Failed to initialize FTS5 table (${NOTE_LOCAL_FTS_TABLE}): ${message}`);
    }
}
async function ensureIndexState(db, nowIso) {
    const state = await db.getOptional(`
    SELECT cursor_updated_at, cursor_id
    FROM note_local_index_state
    WHERE id = ?
    `, [INDEX_STATE_ID]);
    if (state) {
        return state;
    }
    await db.execute(`
    INSERT INTO note_local_index_state (id, cursor_updated_at, cursor_id, updated_at)
    VALUES (?, ?, ?, ?)
    `, [INDEX_STATE_ID, '', '', nowIso()]);
    return {
        cursor_updated_at: '',
        cursor_id: '',
    };
}
async function reindexOneNoteFts(db, row, sourceHash, bodySource, nowIso, tokenize) {
    const updatedAt = noteSortKey(row);
    const indexedAt = nowIso();
    const deleted = isDeleted(row.is_del);
    await db.execute(`DELETE FROM ${NOTE_LOCAL_FTS_TABLE} WHERE note_id = ?`, [row.id]);
    let upserted = false;
    if (!deleted) {
        const titleTokens = tokenize(row.title ?? '', 180).join(' ');
        const tagTokens = tokenize(parseTags(row.tags).join(' '), 180).join(' ');
        const bodyTokens = tokenize(bodySource, 800).join(' ');
        await db.execute(`
      INSERT INTO ${NOTE_LOCAL_FTS_TABLE} (note_id, title, tags, body)
      VALUES (?, ?, ?, ?)
      `, [row.id, titleTokens, tagTokens, bodyTokens]);
        upserted = true;
    }
    const existingMeta = await db.getOptional(`
    SELECT id
    FROM note_local_index_meta
    WHERE id = ?
    `, [row.id]);
    if (existingMeta) {
        await db.execute(`
      UPDATE note_local_index_meta
      SET source_hash = ?, indexed_at = ?, note_updated_at = ?, is_del = ?
      WHERE id = ?
      `, [sourceHash, indexedAt, updatedAt, deleted ? 1 : 0, row.id]);
    }
    else {
        await db.execute(`
      INSERT INTO note_local_index_meta (id, source_hash, indexed_at, note_updated_at, is_del)
      VALUES (?, ?, ?, ?, ?)
      `, [row.id, sourceHash, indexedAt, updatedAt, deleted ? 1 : 0]);
    }
    return { upserted };
}
function parseTags(raw) {
    if (!raw) {
        return [];
    }
    try {
        const parsed = JSON.parse(raw);
        if (!Array.isArray(parsed)) {
            return [];
        }
        return parsed.map((value) => String(value).trim()).filter(Boolean);
    }
    catch {
        return [];
    }
}
function noteSortKey(row) {
    return row.updated_at ?? row.created_at ?? '';
}
function isDeleted(value) {
    return typeof value === 'number' && value !== 0;
}
function selectIndexBodyText(row) {
    const contentMd = row.content_md?.trim();
    if (contentMd) {
        const markdownText = stripMarkdown(contentMd);
        if (markdownText) {
            return markdownText;
        }
    }
    return row.content_text?.trim() ?? '';
}
function createSourceHash(row, bodySource) {
    const normalizedTags = parseTags(row.tags).join('\u0001');
    const payload = JSON.stringify({
        title: row.title ?? '',
        bodySource,
        tags: normalizedTags,
        isDel: isDeleted(row.is_del) ? 1 : 0,
    });
    return crypto.createHash('sha256').update(payload, 'utf8').digest('hex');
}
