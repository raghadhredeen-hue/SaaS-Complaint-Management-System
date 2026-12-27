/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $PublicTenantBrandingResponse = {
    description: `Read without a login, on the tenant's address (\`public_tenant_branding.py\`).`,
    properties: {
        organization_name_ar: {
            type: 'string',
            isRequired: true,
        },
        organization_name_en: {
            type: 'string',
            isRequired: true,
        },
        logo_url: {
            type: 'any-of',
            contains: [{
                type: 'string',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        time_zone: {
            type: 'string',
            isRequired: true,
        },
        brand_color: {
            type: 'any-of',
            contains: [{
                type: 'string',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
    },
} as const;
