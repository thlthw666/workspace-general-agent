import { generateId } from '../../utils/id.js';
import { DinoxError } from '../../utils/errors.js';
function canonicalizeTagPath(value) {
    return value
        .split(/[\\/]+/g)
        .map((segment) => segment.trim())
        .filter(Boolean)
        .join('/');
}
async function getTagNodeColumns(db) {
    const rows = await db.getAll('PRAGMA table_info(c_tag_node)', []);
    return new Set(rows.map((row) => row.name).filter(Boolean));
}
async function loadTagNodes(db, columnNames) {
    const fullPathExpr = columnNames.has('full_path')
        ? (columnNames.has('path_key')
            ? `TRIM(COALESCE(full_path, path_key, ''))`
            : `TRIM(COALESCE(full_path, ''))`)
        : `TRIM(COALESCE(path_key, ''))`;
    const pathKeyExpr = columnNames.has('path_key')
        ? (columnNames.has('full_path')
            ? `TRIM(COALESCE(path_key, full_path, ''))`
            : `TRIM(COALESCE(path_key, ''))`)
        : `TRIM(COALESCE(full_path, ''))`;
    const userIdExpr = columnNames.has('user_id')
        ? `TRIM(COALESCE(user_id, ''))`
        : `''`;
    const emojiExpr = columnNames.has('emoji')
        ? `TRIM(COALESCE(emoji, ''))`
        : `''`;
    const parentIdExpr = columnNames.has('parent_id') ? 'parent_id' : 'NULL';
    const depthExpr = columnNames.has('depth') ? 'depth' : 'NULL';
    const isActualExpr = columnNames.has('is_actual') ? 'is_actual' : 'NULL';
    const isDelExpr = columnNames.has('is_del') ? 'is_del' : 'NULL';
    const updatedOrderExpr = columnNames.has('updated_at') ? 'updated_at DESC,' : '';
    const createdOrderExpr = columnNames.has('created_at') ? 'created_at DESC,' : '';
    const rows = await db.getAll(`
    SELECT
      TRIM(COALESCE(id, '')) AS id,
      ${fullPathExpr} AS full_path,
      ${pathKeyExpr} AS path_key,
      ${parentIdExpr} AS parent_id,
      ${depthExpr} AS depth,
      ${isActualExpr} AS is_actual,
      ${isDelExpr} AS is_del,
      ${userIdExpr} AS user_id,
      ${emojiExpr} AS emoji
    FROM c_tag_node
    WHERE ${fullPathExpr} <> ''
    ORDER BY
      CASE WHEN is_del IS NULL OR is_del = 0 THEN 0 ELSE 1 END ASC,
      CASE WHEN is_actual IS NULL THEN 0 ELSE is_actual END DESC,
      ${updatedOrderExpr}
      ${createdOrderExpr}
      id DESC
    `, []);
    const nodes = new Map();
    for (const row of rows) {
        const id = row.id?.trim() ?? '';
        if (!id) {
            continue;
        }
        const fullPath = canonicalizeTagPath(row.full_path ?? row.path_key ?? '');
        if (!fullPath) {
            continue;
        }
        if (nodes.has(fullPath)) {
            continue;
        }
        nodes.set(fullPath, {
            id,
            fullPath,
            pathKey: canonicalizeTagPath(row.path_key ?? fullPath) || fullPath,
            parentId: row.parent_id ?? null,
            depth: typeof row.depth === 'number' ? row.depth : null,
            isActual: typeof row.is_actual === 'number' ? row.is_actual : null,
            isDel: typeof row.is_del === 'number' ? row.is_del : null,
            userId: row.user_id?.trim() ?? '',
            emoji: row.emoji?.trim() ?? '',
        });
    }
    return nodes;
}
export async function listTags(db) {
    const rows = await db.getAll(`
    SELECT DISTINCT TRIM(COALESCE(full_path, path_key, '')) AS tag
    FROM c_tag_node
    WHERE (is_del IS NULL OR is_del = 0)
      AND (is_actual IS NULL OR is_actual != 0)
      AND TRIM(COALESCE(full_path, path_key, '')) <> ''
    ORDER BY tag COLLATE NOCASE ASC
    `, []);
    return rows.map((row) => row.tag?.trim() ?? '').filter(Boolean);
}
export async function addTag(db, input) {
    const userId = input.userId.trim();
    const emoji = typeof input.emoji === 'string' ? input.emoji.trim() : '';
    const tag = canonicalizeTagPath(input.name);
    if (!tag) {
        throw new DinoxError('Tag name is required');
    }
    const columnNames = await getTagNodeColumns(db);
    if (!columnNames.has('id')) {
        throw new DinoxError('c_tag_node table is missing required column: id');
    }
    if (!columnNames.has('full_path') && !columnNames.has('path_key')) {
        throw new DinoxError('c_tag_node table is missing required column: full_path or path_key');
    }
    const requiredUserColumns = ['user_id'].filter((column) => columnNames.has(column));
    if (requiredUserColumns.length > 0 && !userId) {
        throw new DinoxError(`c_tag_node insert requires ${requiredUserColumns.join(', ')}. Missing persisted userId. Run \`dino auth login\` first.`);
    }
    const nodesByPath = await loadTagNodes(db, columnNames);
    const existingLeaf = nodesByPath.get(tag);
    if (existingLeaf && existingLeaf.isDel !== 1 && existingLeaf.isActual === 1) {
        throw new DinoxError(`Tag already exists: ${tag}`, {
            details: {
                type: 'tag_exists',
                tag,
                id: existingLeaf.id,
                question: 'This tag already exists. Do you want to keep using the existing tag?',
            },
        });
    }
    const timestamp = new Date().toISOString();
    const segments = tag.split('/');
    let createdNodes = 0;
    let restoredNodes = 0;
    let parentId = null;
    let leafId = '';
    for (let i = 0; i < segments.length; i += 1) {
        const path = segments.slice(0, i + 1).join('/');
        const isLeaf = i === segments.length - 1;
        const existing = nodesByPath.get(path);
        if (existing) {
            const assignments = [];
            const params = [];
            const setValue = (column, value) => {
                if (!columnNames.has(column)) {
                    return;
                }
                assignments.push(`${column} = ?`);
                params.push(value);
            };
            if (existing.isDel === 1) {
                setValue('is_del', 0);
            }
            if (isLeaf && existing.isActual !== 1) {
                setValue('is_actual', 1);
            }
            if (columnNames.has('updated_at')) {
                setValue('updated_at', timestamp);
            }
            if (columnNames.has('user_id') && !existing.userId) {
                setValue('user_id', userId);
            }
            if (columnNames.has('parent_id') && existing.parentId == null && parentId !== null) {
                setValue('parent_id', parentId);
            }
            if (columnNames.has('depth') && existing.depth == null) {
                setValue('depth', i);
            }
            if (columnNames.has('full_path') && existing.fullPath !== path) {
                setValue('full_path', path);
            }
            if (columnNames.has('path_key') && existing.pathKey !== path) {
                setValue('path_key', path);
            }
            if (isLeaf && emoji && columnNames.has('emoji') && existing.emoji !== emoji) {
                setValue('emoji', emoji);
            }
            if (assignments.length > 0) {
                params.push(existing.id);
                await db.execute(`
          UPDATE c_tag_node
          SET ${assignments.join(', ')}
          WHERE id = ?
          `, params);
                if (existing.isDel === 1) {
                    restoredNodes += 1;
                    existing.isDel = 0;
                }
                if (isLeaf && existing.isActual !== 1) {
                    existing.isActual = 1;
                }
            }
            parentId = existing.id;
            if (isLeaf) {
                leafId = existing.id;
            }
            continue;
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
        pushInsert('user_id', userId);
        pushInsert('emoji', isLeaf && emoji ? emoji : null);
        pushInsert('full_path', path);
        pushInsert('path_key', path);
        pushInsert('parent_id', parentId);
        pushInsert('depth', i);
        pushInsert('is_actual', isLeaf ? 1 : 0);
        pushInsert('is_del', 0);
        pushInsert('created_at', timestamp);
        pushInsert('updated_at', timestamp);
        pushInsert('meta', '{}');
        const insertColumns = insertEntries.map(([column]) => column);
        const placeholders = insertColumns.map(() => '?').join(', ');
        const insertParams = insertEntries.map(([, value]) => value);
        await db.execute(`
      INSERT INTO c_tag_node (${insertColumns.join(', ')})
      VALUES (${placeholders})
      `, insertParams);
        const node = {
            id,
            fullPath: path,
            pathKey: path,
            parentId,
            depth: i,
            isActual: isLeaf ? 1 : 0,
            isDel: 0,
            userId,
            emoji: isLeaf && emoji ? emoji : '',
        };
        nodesByPath.set(path, node);
        createdNodes += 1;
        parentId = id;
        if (isLeaf) {
            leafId = id;
        }
    }
    if (!leafId) {
        throw new DinoxError(`Failed to create tag: ${tag}`);
    }
    return {
        id: leafId,
        tag,
        createdNodes,
        restoredNodes,
    };
}
