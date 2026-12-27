/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintSubmissionRequest = {
    properties: {
        complaint_title: {
            type: 'string',
            isRequired: true,
            maxLength: 200,
            minLength: 1,
        },
        complaint_description: {
            type: 'string',
            isRequired: true,
            maxLength: 5000,
            minLength: 1,
        },
        form_version_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
        },
        complaint_type_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
        },
        form_answers: {
            type: 'dictionary',
            contains: {
                type: 'any-of',
                contains: [{
                    type: 'string',
                }, {
                    type: 'number',
                }, {
                    type: 'number',
                }, {
                    type: 'null',
                }],
            },
        },
    },
} as const;
