/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $InternalCommentResponse = {
    properties: {
        internal_comment_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        comment_text: {
            type: 'string',
            isRequired: true,
        },
        written_by_account_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        written_by_display_name: {
            type: 'string',
            isRequired: true,
        },
        written_at: {
            type: 'string',
            isRequired: true,
            format: 'date-time',
        },
        edited_at: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'date-time',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        change_window_ends_at: {
            type: 'string',
            isRequired: true,
            format: 'date-time',
        },
    },
} as const;
