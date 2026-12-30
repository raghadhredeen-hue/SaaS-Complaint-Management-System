/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $SimilarComplaintsResponse = {
    properties: {
        is_embedding_available: {
            type: 'boolean',
            isRequired: true,
        },
        similar_complaints: {
            type: 'array',
            contains: {
                type: 'SimilarComplaintResponse',
            },
            isRequired: true,
        },
    },
} as const;
