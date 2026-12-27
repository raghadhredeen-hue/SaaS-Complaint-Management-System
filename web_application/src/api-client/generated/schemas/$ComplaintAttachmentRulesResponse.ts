/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintAttachmentRulesResponse = {
    description: `What the file picker accepts, from the same constants the server enforces (FR-30).`,
    properties: {
        maximum_attachments: {
            type: 'number',
            isRequired: true,
        },
        maximum_size_in_bytes: {
            type: 'number',
            isRequired: true,
        },
        allowed_extensions: {
            type: 'array',
            contains: {
                type: 'string',
            },
            isRequired: true,
        },
    },
} as const;
