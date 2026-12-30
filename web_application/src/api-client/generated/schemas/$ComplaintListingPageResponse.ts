/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintListingPageResponse = {
    properties: {
        complaints: {
            type: 'any-of',
            contains: [{
                type: 'array',
                contains: {
                    type: 'ComplaintForStaffResponse',
                },
            }, {
                type: 'array',
                contains: {
                    type: 'ComplaintForCustomerResponse',
                },
            }],
            isRequired: true,
        },
        total_count: {
            type: 'number',
            isRequired: true,
        },
        page_number: {
            type: 'number',
            isRequired: true,
        },
        page_size: {
            type: 'number',
            isRequired: true,
        },
    },
} as const;
