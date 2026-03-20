export const mcpTools = [
    {
        name: 'dinox_search_notes',
        description: 'Search notes by keyword, tags, date range, or SQL expression',
        inputSchema: {
            type: 'object',
            properties: {
                query: { type: 'string', description: 'Search keyword' },
                tags: { type: 'string', description: 'Tag expression (AND/OR/NOT)' },
                from: { type: 'string', description: 'Start date (YYYY-MM-DD)' },
                to: { type: 'string', description: 'End date (YYYY-MM-DD)' },
                days: { type: 'number', description: 'Recent N days' },
                box: { type: 'string', description: 'Zettel box name' },
                limit: { type: 'number', description: 'Max results (default: 50)' },
                offset: { type: 'number', description: 'Result offset (default: 0)' },
                fields: {
                    type: 'array',
                    items: { type: 'string' },
                    description: 'Returned fields: id,title,summary,tags,created_at,zettel_boxes',
                },
            },
        },
    },
    {
        name: 'dinox_get_note',
        description: 'Get note details by ID',
        inputSchema: {
            type: 'object',
            properties: {
                id: { type: 'string', description: 'Note ID' },
            },
            required: ['id'],
        },
    },
    {
        name: 'dinox_create_note',
        description: 'Create a new note',
        inputSchema: {
            type: 'object',
            properties: {
                title: { type: 'string', description: 'Note title' },
                content: { type: 'string', description: 'Markdown content' },
                tags: { type: 'array', items: { type: 'string' }, description: 'Tags' },
                boxes: { type: 'array', items: { type: 'string' }, description: 'Zettel boxes' },
            },
            required: ['title', 'content'],
        },
    },
    {
        name: 'dinox_graph_backlinks',
        description: 'Get notes that link to this note',
        inputSchema: {
            type: 'object',
            properties: {
                id: { type: 'string', description: 'Note ID' },
            },
            required: ['id'],
        },
    },
    {
        name: 'dinox_graph_outlinks',
        description: 'Get notes that this note links to',
        inputSchema: {
            type: 'object',
            properties: {
                id: { type: 'string', description: 'Note ID' },
            },
            required: ['id'],
        },
    },
    {
        name: 'dinox_graph_related',
        description: 'Get related notes within N degrees',
        inputSchema: {
            type: 'object',
            properties: {
                id: { type: 'string', description: 'Note ID' },
                depth: { type: 'number', description: 'Degrees (1-5, default: 2)' },
            },
            required: ['id'],
        },
    },
    {
        name: 'dinox_graph_stats',
        description: 'Get graph statistics for notes and links',
        inputSchema: {
            type: 'object',
            properties: {},
        },
    },
    {
        name: 'dinox_search_todos',
        description: 'Search todo tasks',
        inputSchema: {
            type: 'object',
            properties: {
                query: { type: 'string', description: 'Task text query' },
                status: { type: 'string', enum: ['all', 'completed', 'uncompleted'], description: 'Task status' },
                tags: { type: 'array', items: { type: 'string' }, description: 'Task tags' },
                limit: { type: 'number', description: 'Max results (default: 50)' },
            },
        },
    },
];
