import { generateId } from '../../utils/id.js';
import { DinoxError } from '../../utils/errors.js';
function normalizeName(value) {
    return value.trim();
}
function normalizeLookup(value) {
    return normalizeName(value).toLowerCase();
}
async function getBoxColumns(db) {
    const rows = await db.getAll('PRAGMA table_info(c_zettel_box)', []);
    return new Set(rows.map((row) => row.name).filter(Boolean));
}
async function listBoxRowsForWrite(db) {
    return db.getAll(`
    SELECT
      TRIM(COALESCE(id, '')) AS id,
      TRIM(COALESCE(name, '')) AS name,
      TRIM(COALESCE(description, '')) AS description,
      TRIM(COALESCE(color, '')) AS color,
      is_del,
      TRIM(COALESCE(user_no, '')) AS user_no
    FROM c_zettel_box
    WHERE TRIM(COALESCE(id, '')) <> ''
    ORDER BY
      CASE WHEN is_del IS NULL OR is_del = 0 THEN 0 ELSE 1 END ASC,
      updated_at DESC,
      created_at DESC,
      id DESC
    `, []);
}
export async function listBoxes(db) {
    const rows = await db.getAll(`
    SELECT DISTINCT
      TRIM(COALESCE(id, '')) AS id,
      TRIM(COALESCE(name, '')) AS name,
      TRIM(COALESCE(description, '')) AS description
    FROM c_zettel_box
    WHERE (is_del IS NULL OR is_del = 0)
      AND TRIM(COALESCE(id, '')) <> ''
    ORDER BY name COLLATE NOCASE ASC, id ASC
    `, []);
    return rows
        .map((row) => ({
        id: row.id?.trim() ?? '',
        name: row.name?.trim() ?? '',
        description: row.description?.trim() ?? '',
    }))
        .filter((row) => row.id.length > 0);
}
export async function addBox(db, input) {
    const userId = input.userId.trim();
    const name = normalizeName(input.name);
    if (!name) {
        throw new DinoxError('Box name is required');
    }
    const description = normalizeName(input.description ?? '');
    const color = normalizeName(input.color ?? '');
    const lookup = normalizeLookup(name);
    const columnNames = await getBoxColumns(db);
    const requiredColumns = ['id', 'name', 'user_no'];
    const missingRequired = requiredColumns.filter((column) => !columnNames.has(column));
    if (missingRequired.length > 0) {
        throw new DinoxError(`c_zettel_box table is missing required columns: ${missingRequired.join(', ')}`);
    }
    if (!userId) {
        throw new DinoxError('c_zettel_box insert requires user_no. Missing persisted userId. Run `dino auth login` first.');
    }
    const rows = await listBoxRowsForWrite(db);
    const sameNameRows = rows.filter((row) => normalizeLookup(row.name ?? '') === lookup);
    const activeRows = sameNameRows.filter((row) => row.is_del !== 1);
    if (activeRows.length > 0) {
        const ids = activeRows.map((row) => row.id?.trim() ?? '').filter(Boolean);
        throw new DinoxError(`Zettel box already exists: ${name}`, {
            details: {
                type: 'box_exists',
                name,
                ids,
                question: 'This box already exists. Do you want to keep using the existing box?',
            },
        });
    }
    const timestamp = new Date().toISOString();
    const deletedRow = sameNameRows.find((row) => (row.id?.trim() ?? '').length > 0);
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
        setValue('is_del', 0);
        setValue('updated_at', timestamp);
        if (description) {
            setValue('description', description);
        }
        if (color) {
            setValue('color', color);
        }
        setValue('user_no', userId);
        if (setParts.length > 0) {
            params.push(deletedRow.id);
            await db.execute(`
        UPDATE c_zettel_box
        SET ${setParts.join(', ')}
        WHERE id = ?
        `, params);
        }
        return {
            id: deletedRow.id,
            name,
            description: description || (deletedRow.description?.trim() ?? ''),
            color: color || (deletedRow.color?.trim() ?? ''),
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
    pushInsert('description', description || null);
    pushInsert('color', color || null);
    pushInsert('priority', 0);
    pushInsert('is_show', 1);
    pushInsert('cover_url', '');
    pushInsert('created_at', timestamp);
    pushInsert('updated_at', timestamp);
    pushInsert('extra_data', '{}');
    pushInsert('user_no', userId);
    pushInsert('is_del', 0);
    const insertColumns = insertEntries.map(([column]) => column);
    const placeholders = insertColumns.map(() => '?').join(', ');
    const insertParams = insertEntries.map(([, value]) => value);
    await db.execute(`
    INSERT INTO c_zettel_box (${insertColumns.join(', ')})
    VALUES (${placeholders})
    `, insertParams);
    return {
        id,
        name,
        description,
        color,
        restored: false,
    };
}
