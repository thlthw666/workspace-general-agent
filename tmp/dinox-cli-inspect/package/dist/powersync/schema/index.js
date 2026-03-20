import { Schema } from '@powersync/common';
import { c_note } from './note.js';
import { c_note_embed, c_note_history, c_note_link, note_local_history } from './notesExtras.js';
import { c_card_box, c_card_note, c_cmd, c_note_template, c_zettel_box } from './content.js';
import { c_local_config, app_local_store, c_config_property, c_user_config, c_user_config_advanced, note_local_index_meta, note_local_index_state, } from './local.js';
import { c_project, c_project_board, c_project_item, c_thread, c_chat_message, c_resource } from './projects.js';
import { c_tag, c_tag_node, c_tag_preference } from './tags.js';
export const AppSchema = new Schema({
    c_local_config,
    app_local_store,
    c_config_property,
    c_note,
    c_note_embed,
    c_note_history,
    note_local_history,
    c_note_link,
    c_card_box,
    c_card_note,
    c_cmd,
    c_note_template,
    c_tag,
    c_tag_node,
    c_tag_preference,
    c_user_config,
    c_zettel_box,
    c_project,
    c_project_board,
    c_project_item,
    c_thread,
    c_chat_message,
    c_resource,
    c_user_config_advanced,
    note_local_index_meta,
    note_local_index_state,
});
