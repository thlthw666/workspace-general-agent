import { Table } from '@powersync/common';
export declare const c_local_config: Table<{
    id: import("@powersync/common").BaseColumnType<string | null>;
    local_key: import("@powersync/common").BaseColumnType<string | null>;
    local_value: import("@powersync/common").BaseColumnType<string | null>;
    created_at: import("@powersync/common").BaseColumnType<string | null>;
    updated_at: import("@powersync/common").BaseColumnType<string | null>;
    is_del: import("@powersync/common").BaseColumnType<number | null>;
    description: import("@powersync/common").BaseColumnType<string | null>;
}>;
export declare const app_local_store: Table<{
    id: import("@powersync/common").BaseColumnType<string | null>;
    namespace: import("@powersync/common").BaseColumnType<string | null>;
    key: import("@powersync/common").BaseColumnType<string | null>;
    value: import("@powersync/common").BaseColumnType<string | null>;
    value_type: import("@powersync/common").BaseColumnType<string | null>;
    expires_at: import("@powersync/common").BaseColumnType<string | null>;
    metadata: import("@powersync/common").BaseColumnType<string | null>;
    updated_at: import("@powersync/common").BaseColumnType<string | null>;
}>;
export declare const c_config_property: Table<{
    id: import("@powersync/common").BaseColumnType<string | null>;
    c_key: import("@powersync/common").BaseColumnType<string | null>;
    c_value: import("@powersync/common").BaseColumnType<string | null>;
    created_at: import("@powersync/common").BaseColumnType<string | null>;
    updated_at: import("@powersync/common").BaseColumnType<string | null>;
    is_del: import("@powersync/common").BaseColumnType<number | null>;
    user_id: import("@powersync/common").BaseColumnType<string | null>;
    description: import("@powersync/common").BaseColumnType<string | null>;
}>;
export declare const c_user_config: Table<{
    id: import("@powersync/common").BaseColumnType<string | null>;
    config: import("@powersync/common").BaseColumnType<string | null>;
    memory: import("@powersync/common").BaseColumnType<string | null>;
    extra_data: import("@powersync/common").BaseColumnType<string | null>;
    is_del: import("@powersync/common").BaseColumnType<number | null>;
    hot_words: import("@powersync/common").BaseColumnType<string | null>;
}>;
export declare const c_user_config_advanced: Table<{
    id: import("@powersync/common").BaseColumnType<string | null>;
    created_at: import("@powersync/common").BaseColumnType<string | null>;
    updated_at: import("@powersync/common").BaseColumnType<string | null>;
    extra_data: import("@powersync/common").BaseColumnType<string | null>;
    s3_config: import("@powersync/common").BaseColumnType<string | null>;
    global_memory_config: import("@powersync/common").BaseColumnType<string | null>;
    mcp_servers: import("@powersync/common").BaseColumnType<string | null>;
    is_del: import("@powersync/common").BaseColumnType<number | null>;
    user_id: import("@powersync/common").BaseColumnType<string | null>;
}>;
/**
 * Per-note index metadata used for incremental updates.
 */
export declare const note_local_index_meta: Table<{
    id: import("@powersync/common").BaseColumnType<string | null>;
    source_hash: import("@powersync/common").BaseColumnType<string | null>;
    indexed_at: import("@powersync/common").BaseColumnType<string | null>;
    note_updated_at: import("@powersync/common").BaseColumnType<string | null>;
    is_del: import("@powersync/common").BaseColumnType<number | null>;
}>;
/**
 * Cursor state for incremental scanning.
 */
export declare const note_local_index_state: Table<{
    id: import("@powersync/common").BaseColumnType<string | null>;
    cursor_updated_at: import("@powersync/common").BaseColumnType<string | null>;
    cursor_id: import("@powersync/common").BaseColumnType<string | null>;
    updated_at: import("@powersync/common").BaseColumnType<string | null>;
}>;
