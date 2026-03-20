import { generateId } from '../../utils/id.js';
import { DinoxError } from '../../utils/errors.js';
function normalizeText(value) {
    return value.trim();
}
function normalizeLookup(value) {
    return normalizeText(value).toLowerCase();
}
async function getPromptColumns(db) {
    const rows = await db.getAll('PRAGMA table_info(c_cmd)', []);
    return new Set(rows.map((row) => row.name).filter(Boolean));
}
async function listPromptRowsForWrite(db, columnNames) {
    const isDelExpr = columnNames.has('is_del') ? 'is_del' : 'NULL';
    const userIdExpr = columnNames.has('user_id') ? `TRIM(COALESCE(user_id, ''))` : `''`;
    const activeFirstExpr = columnNames.has('is_del')
        ? 'CASE WHEN is_del IS NULL OR is_del = 0 THEN 0 ELSE 1 END'
        : '0';
    const updateOrderExpr = columnNames.has('update_at') ? 'update_at DESC,' : '';
    const insertOrderExpr = columnNames.has('insert_at') ? 'insert_at DESC,' : '';
    return db.getAll(`
    SELECT
      TRIM(COALESCE(id, '')) AS id,
      TRIM(COALESCE(name, '')) AS name,
      TRIM(COALESCE(cmd, '')) AS cmd,
      ${isDelExpr} AS is_del,
      ${userIdExpr} AS user_id
    FROM c_cmd
    WHERE TRIM(COALESCE(id, '')) <> ''
    ORDER BY
      ${activeFirstExpr} ASC,
      ${updateOrderExpr}
      ${insertOrderExpr}
      id DESC
    `, []);
}
export async function listPrompts(db) {
    const rows = await db.getAll(`
    SELECT DISTINCT
      TRIM(COALESCE(name, '')) AS name,
      TRIM(COALESCE(cmd, '')) AS cmd
    FROM c_cmd
    WHERE (is_del IS NULL OR is_del = 0)
      AND TRIM(COALESCE(name, '')) <> ''
      AND TRIM(COALESCE(cmd, '')) <> ''
    ORDER BY COALESCE(priority, 0) DESC, name COLLATE NOCASE ASC, cmd COLLATE NOCASE ASC
    `, []);
    return rows
        .map((row) => ({
        name: row.name?.trim() ?? '',
        cmd: row.cmd?.trim() ?? '',
    }))
        .filter((row) => row.name.length > 0 && row.cmd.length > 0);
}
export async function addPrompt(db, input) {
    const name = normalizeText(input.name);
    if (!name) {
        throw new DinoxError('Prompt name is required');
    }
    const cmd = normalizeText(input.cmd);
    if (!cmd) {
        throw new DinoxError('Prompt cmd is required');
    }
    const userId = normalizeText(input.userId);
    const nameLookup = normalizeLookup(name);
    const cmdLookup = normalizeLookup(cmd);
    const columnNames = await getPromptColumns(db);
    const requiredColumns = ['id', 'name', 'cmd'];
    const missingRequired = requiredColumns.filter((column) => !columnNames.has(column));
    if (missingRequired.length > 0) {
        throw new DinoxError(`c_cmd table is missing required columns: ${missingRequired.join(', ')}`);
    }
    if (columnNames.has('user_id') && !userId) {
        throw new DinoxError('c_cmd insert requires user_id. Missing persisted userId. Run `dino auth login` first.');
    }
    const rows = await listPromptRowsForWrite(db, columnNames);
    const samePromptRows = rows.filter((row) => {
        return normalizeLookup(row.name ?? '') === nameLookup && normalizeLookup(row.cmd ?? '') === cmdLookup;
    });
    const activeRows = samePromptRows.filter((row) => row.is_del !== 1);
    if (activeRows.length > 0) {
        const ids = activeRows.map((row) => row.id?.trim() ?? '').filter(Boolean);
        throw new DinoxError(`Prompt already exists: ${name}`, {
            details: {
                type: 'prompt_exists',
                name,
                cmd,
                ids,
                question: 'This prompt already exists. Do you want to keep using the existing prompt?',
            },
        });
    }
    const timestamp = new Date().toISOString();
    const deletedRow = samePromptRows.find((row) => (row.id?.trim() ?? '').length > 0);
    if (deletedRow?.id) {
        const setParts = [];
        const params = [];
        const setValue = (column, value) => {
            if (!columnNames.has(column)) {
                return;
            }
            setParts.push(`${column} = ?`);
            params.push(value);
        };
        setValue('name', name);
        setValue('cmd', cmd);
        setValue('is_del', 0);
        setValue('update_at', timestamp);
        setValue('user_id', userId);
        if (setParts.length > 0) {
            params.push(deletedRow.id);
            await db.execute(`
        UPDATE c_cmd
        SET ${setParts.join(', ')}
        WHERE id = ?
        `, params);
        }
        return {
            id: deletedRow.id,
            name,
            cmd,
            restored: true,
        };
    }
    const id = generateId();
    const insertEntries = [];
    const pushInsert = (column, value) => {
        if (!columnNames.has(column)) {
            return;
        }
        insertEntries.push([column, value]);
    };
    pushInsert('id', id);
    pushInsert('name', name);
    pushInsert('cmd', cmd);
    pushInsert('zone', '');
    pushInsert('type', 'custom');
    pushInsert('priority', 0);
    pushInsert('is_show', 1);
    pushInsert('description', '');
    pushInsert('extra_data', '{}');
    pushInsert('user_id', userId);
    pushInsert('insert_at', timestamp);
    pushInsert('update_at', timestamp);
    pushInsert('is_del', 0);
    pushInsert('template_id', '');
    pushInsert('meta_data', '{}');
    pushInsert('output', 'markdown');
    pushInsert('output_param', '{}');
    pushInsert('category', '');
    const insertColumns = insertEntries.map(([column]) => column);
    const placeholders = insertColumns.map(() => '?').join(', ');
    const insertParams = insertEntries.map(([, value]) => value);
    await db.execute(`
    INSERT INTO c_cmd (${insertColumns.join(', ')})
    VALUES (${placeholders})
    `, insertParams);
    return {
        id,
        name,
        cmd,
        restored: false,
    };
}
