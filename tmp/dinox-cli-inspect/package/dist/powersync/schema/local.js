import { column, Table } from '@powersync/common';
export const c_local_config = new Table({
    id: column.text,
    local_key: column.text,
    local_value: column.text,
    created_at: column.text,
    updated_at: column.text,
    is_del: column.integer,
    description: column.text,
}, {
    localOnly: true,
});
export const app_local_store = new Table({
    id: column.text,
    namespace: column.text,
    key: column.text,
    value: column.text,
    value_type: column.text,
    expires_at: column.text,
    metadata: column.text,
    updated_at: column.text,
}, {
    localOnly: true,
});
export const c_config_property = new Table({
    id: column.text,
    c_key: column.text,
    c_value: column.text,
    created_at: column.text,
    updated_at: column.text,
    is_del: column.integer,
    user_id: column.text,
    description: column.text,
});
export const c_user_config = new Table({
    id: column.text,
    config: column.text,
    memory: column.text,
    extra_data: column.text,
    is_del: column.integer,
    hot_words: column.text,
});
export const c_user_config_advanced = new Table({
    id: column.text,
    created_at: column.text,
    updated_at: column.text,
    extra_data: column.text,
    s3_config: column.text,
    global_memory_config: column.text,
    mcp_servers: column.text,
    is_del: column.integer,
    user_id: column.text,
});
/**
 * Per-note index metadata used for incremental updates.
 */
export const note_local_index_meta = new Table({
    id: column.text,
    source_hash: column.text,
    indexed_at: column.text,
    note_updated_at: column.text,
    is_del: column.integer,
}, {
    localOnly: true,
    indexes: {
        index_meta_id: ['id'],
        index_meta_updated: ['note_updated_at', 'id'],
    },
});
/**
 * Cursor state for incremental scanning.
 */
export const note_local_index_state = new Table({
    id: column.text,
    cursor_updated_at: column.text,
    cursor_id: column.text,
    updated_at: column.text,
}, {
    localOnly: true,
    indexes: {
        index_state_id: ['id'],
    },
});
