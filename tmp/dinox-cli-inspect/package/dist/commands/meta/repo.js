export async function getMetaStats(db) {
    const [notesRow, tagsRow, boxesRow, latestNoteRow] = await Promise.all([
        db.getOptional(`
      SELECT COUNT(1) AS count
      FROM c_note n
      WHERE n.is_del IS NULL OR n.is_del = 0
      `, []),
        db.getOptional(`
      SELECT COUNT(1) AS count
      FROM c_tag_node t
      WHERE t.is_del IS NULL OR t.is_del = 0
      `, []),
        db.getOptional(`
      SELECT COUNT(1) AS count
      FROM c_zettel_box b
      WHERE b.is_del IS NULL OR b.is_del = 0
      `, []),
        db.getOptional(`
      SELECT MAX(COALESCE(n.updated_at, n.created_at)) AS latest
      FROM c_note n
      WHERE n.is_del IS NULL OR n.is_del = 0
      `, []),
    ]);
    return {
        notes_count: Number(notesRow?.count ?? 0),
        tags_count: Number(tagsRow?.count ?? 0),
        boxes_count: Number(boxesRow?.count ?? 0),
        latest_note_updated_at: latestNoteRow?.latest ?? null,
    };
}
export function getMetaSchema() {
    return {
        version: 1,
        entities: {
            note_search_result: {
                fields: ['id', 'title', 'summary', 'tags', 'created_at', 'zettel_boxes'],
                meta_fields: [
                    'query',
                    'returned_count',
                    'total_count',
                    'stale',
                    'pagination.limit',
                    'pagination.offset',
                    'pagination.has_more',
                    'fields',
                    'applied_filters',
                ],
            },
            note_context: {
                fields: [
                    'id',
                    'title',
                    'summary',
                    'tags',
                    'created_at',
                    'updated_at',
                    'is_del',
                    'zettel_boxes',
                    'links.backlinks',
                    'links.outlinks',
                ],
            },
            graph_stats: {
                fields: ['notes_count', 'links_count', 'connected_notes_count', 'isolated_notes_count'],
            },
            meta_stats: {
                fields: ['notes_count', 'tags_count', 'boxes_count', 'latest_note_updated_at'],
            },
        },
    };
}
