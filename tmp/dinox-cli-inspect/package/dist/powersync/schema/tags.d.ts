import { Table } from '@powersync/common';
export declare const c_tag: Table<{
    id: import("@powersync/common").BaseColumnType<string | null>;
    tags: import("@powersync/common").BaseColumnType<string | null>;
    insert_at: import("@powersync/common").BaseColumnType<string | null>;
    extra_data: import("@powersync/common").BaseColumnType<string | null>;
    update_at: import("@powersync/common").BaseColumnType<string | null>;
    user_id: import("@powersync/common").BaseColumnType<string | null>;
    is_del: import("@powersync/common").BaseColumnType<number | null>;
    favorite_tags: import("@powersync/common").BaseColumnType<string | null>;
}>;
export declare const c_tag_node: Table<{
    id: import("@powersync/common").BaseColumnType<string | null>;
    user_id: import("@powersync/common").BaseColumnType<string | null>;
    emoji: import("@powersync/common").BaseColumnType<string | null>;
    full_path: import("@powersync/common").BaseColumnType<string | null>;
    path_key: import("@powersync/common").BaseColumnType<string | null>;
    parent_id: import("@powersync/common").BaseColumnType<string | null>;
    depth: import("@powersync/common").BaseColumnType<number | null>;
    is_actual: import("@powersync/common").BaseColumnType<number | null>;
    is_del: import("@powersync/common").BaseColumnType<number | null>;
    created_at: import("@powersync/common").BaseColumnType<string | null>;
    updated_at: import("@powersync/common").BaseColumnType<string | null>;
    meta: import("@powersync/common").BaseColumnType<string | null>;
}>;
export declare const c_tag_preference: Table<{
    id: import("@powersync/common").BaseColumnType<string | null>;
    user_id: import("@powersync/common").BaseColumnType<string | null>;
    tag_id: import("@powersync/common").BaseColumnType<string | null>;
    is_favorite: import("@powersync/common").BaseColumnType<number | null>;
    is_expanded: import("@powersync/common").BaseColumnType<number | null>;
    pinned_at: import("@powersync/common").BaseColumnType<string | null>;
    sort_rank: import("@powersync/common").BaseColumnType<number | null>;
    pinned_rank: import("@powersync/common").BaseColumnType<number | null>;
    created_at: import("@powersync/common").BaseColumnType<string | null>;
    updated_at: import("@powersync/common").BaseColumnType<string | null>;
}>;
