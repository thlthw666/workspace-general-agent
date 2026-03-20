export async function getBacklinks(db, noteId) {
    const rows = await db.getAll(`SELECT
      l.id,
      l.src_note_id,
      l.dst_note_id,
      l.relation,
      l.created_at,
      n.title
    FROM c_note_link l
    LEFT JOIN c_note n ON l.src_note_id = n.id
    WHERE l.dst_note_id = ? AND l.is_del = 0 AND (n.is_del = 0 OR n.is_del IS NULL)
    ORDER BY l.created_at DESC`, [noteId]);
    const backlinks = rows.map((row) => ({
        note_id: row.src_note_id,
        title: row.title || '',
        relation: row.relation,
        link_created_at: row.created_at,
    }));
    return {
        note_id: noteId,
        backlinks,
        count: backlinks.length,
    };
}
export async function getOutlinks(db, noteId) {
    const rows = await db.getAll(`SELECT
      l.id,
      l.src_note_id,
      l.dst_note_id,
      l.relation,
      l.created_at,
      n.title
    FROM c_note_link l
    LEFT JOIN c_note n ON l.dst_note_id = n.id
    WHERE l.src_note_id = ? AND l.is_del = 0 AND (n.is_del = 0 OR n.is_del IS NULL)
    ORDER BY l.created_at DESC`, [noteId]);
    const outlinks = rows.map((row) => ({
        note_id: row.dst_note_id,
        title: row.title || '',
        relation: row.relation,
        link_created_at: row.created_at,
    }));
    return {
        note_id: noteId,
        outlinks,
        count: outlinks.length,
    };
}
export async function getRelatedNotes(db, noteId, depth = 2) {
    const visited = new Set([noteId]);
    const related = new Map();
    async function traverse(currentId, currentDepth) {
        if (currentDepth > depth)
            return;
        const [backlinks, outlinks] = await Promise.all([
            getBacklinks(db, currentId),
            getOutlinks(db, currentId),
        ]);
        for (const link of [...backlinks.backlinks, ...outlinks.outlinks]) {
            if (!visited.has(link.note_id)) {
                visited.add(link.note_id);
                related.set(link.note_id, link);
                if (currentDepth < depth) {
                    await traverse(link.note_id, currentDepth + 1);
                }
            }
        }
    }
    await traverse(noteId, 1);
    return {
        note_id: noteId,
        related: Array.from(related.values()),
        count: related.size,
        depth,
    };
}
export async function getGraphStats(db) {
    const [notesCountRow, linksCountRow, connectedCountRow] = await Promise.all([
        db.getOptional(`
      SELECT COUNT(1) AS count
      FROM c_note n
      WHERE n.is_del IS NULL OR n.is_del = 0
      `, []),
        db.getOptional(`
      SELECT COUNT(1) AS count
      FROM c_note_link l
      JOIN c_note src ON src.id = l.src_note_id
      JOIN c_note dst ON dst.id = l.dst_note_id
      WHERE l.is_del = 0
        AND (src.is_del IS NULL OR src.is_del = 0)
        AND (dst.is_del IS NULL OR dst.is_del = 0)
      `, []),
        db.getOptional(`
      SELECT COUNT(1) AS count
      FROM (
        SELECT DISTINCT note_id
        FROM (
          SELECT l.src_note_id AS note_id
          FROM c_note_link l
          JOIN c_note src ON src.id = l.src_note_id
          JOIN c_note dst ON dst.id = l.dst_note_id
          WHERE l.is_del = 0
            AND (src.is_del IS NULL OR src.is_del = 0)
            AND (dst.is_del IS NULL OR dst.is_del = 0)
          UNION
          SELECT l.dst_note_id AS note_id
          FROM c_note_link l
          JOIN c_note src ON src.id = l.src_note_id
          JOIN c_note dst ON dst.id = l.dst_note_id
          WHERE l.is_del = 0
            AND (src.is_del IS NULL OR src.is_del = 0)
            AND (dst.is_del IS NULL OR dst.is_del = 0)
        ) all_linked
      ) linked_notes
      `, []),
    ]);
    const notesCount = Number(notesCountRow?.count ?? 0);
    const linksCount = Number(linksCountRow?.count ?? 0);
    const connectedNotesCount = Number(connectedCountRow?.count ?? 0);
    return {
        notes_count: notesCount,
        links_count: linksCount,
        connected_notes_count: connectedNotesCount,
        isolated_notes_count: Math.max(notesCount - connectedNotesCount, 0),
    };
}
