/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { InterfaceLanguage } from './InterfaceLanguage';
export type TenantRegistrationRequest = {
    display_name: string;
    tenant_slug: string;
    tenant_admin_display_name: string;
    tenant_admin_email: string;
    tenant_admin_preferred_language: InterfaceLanguage;
    time_zone?: string;
    initial_logo_file_name?: string;
    initial_logo_content_base64?: string;
    password: string;
};

