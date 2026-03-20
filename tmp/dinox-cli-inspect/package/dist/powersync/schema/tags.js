import { column, Table } from '@powersync/common';
export const c_tag = new Table({
    id: column.text,
    tags: column.text,
    insert_at: column.text,
    extra_data: column.text,
    update_at: column.text,
    user_id: column.text,
    is_del: column.integer,
    favorite_tags: column.text,
});
export const c_tag_node = new Table({
    id: column.text,
    user_id: column.text,
    emoji: column.text,
    full_path: column.text,
    path_key: column.text,
    parent_id: column.text,
    depth: column.integer,
    is_actual: column.integer,
    is_del: column.integer,
    created_at: column.text,
    updated_at: column.text,
    meta: column.text,
});
export const c_tag_preference = new Table({
    id: column.text,
    user_id: column.text,
    tag_id: column.text,
    is_favorite: column.integer,
    is_expanded: column.integer,
    pinned_at: column.text,
    sort_rank: column.integer,
    pinned_rank: column.integer,
    created_at: column.text,
    updated_at: column.text,
});
