/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintFormPublicationRequest = {
    description: `The whole form, in order: saving it publishes it as a new version.`,
    properties: {
        fields: {
            type: 'array',
            contains: {
                type: 'ComplaintFormFieldInput',
            },
            isRequired: true,
        },
    },
} as const;
