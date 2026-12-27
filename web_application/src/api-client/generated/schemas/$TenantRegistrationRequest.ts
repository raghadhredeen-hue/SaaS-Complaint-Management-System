/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $TenantRegistrationRequest = {
    properties: {
        display_name: {
            type: 'string',
            isRequired: true,
            maxLength: 120,
            minLength: 1,
        },
        tenant_slug: {
            type: 'string',
            isRequired: true,
            maxLength: 40,
            minLength: 1,
        },
        tenant_admin_display_name: {
            type: 'string',
            isRequired: true,
            maxLength: 120,
            minLength: 1,
        },
        tenant_admin_email: {
            type: 'string',
            isRequired: true,
            maxLength: 254,
            minLength: 3,
        },
        tenant_admin_preferred_language: {
            type: 'InterfaceLanguage',
            isRequired: true,
        },
        time_zone: {
            type: 'string',
        },
        initial_logo_file_name: {
            type: 'string',
        },
        initial_logo_content_base64: {
            type: 'string',
        },
        password: {
            type: 'string',
            isRequired: true,
            maxLength: 200,
            minLength: 8,
        },
    },
} as const;
