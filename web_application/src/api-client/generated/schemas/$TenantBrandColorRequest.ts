/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $TenantBrandColorRequest = {
    properties: {
        brand_color: {
            type: 'any-of',
            contains: [{
                type: 'string',
                pattern: '^#[0-9A-Fa-f]{6}$',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
    },
} as const;
