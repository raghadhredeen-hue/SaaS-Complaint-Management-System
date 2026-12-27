/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * The whole form: the tenant admin sends every field, and an empty optional field clears it.
 */
export type TenantProfileRevisionRequest = {
    organization_name_ar: string;
    organization_name_en: string;
    contact_email?: (string | null);
    contact_phone_number?: (string | null);
    postal_address?: (string | null);
    working_hours?: (string | null);
    time_zone?: (string | null);
};

