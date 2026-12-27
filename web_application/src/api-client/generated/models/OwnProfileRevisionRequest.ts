/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { InterfaceLanguage } from './InterfaceLanguage';
/**
 * Only the fields sent change (FR-26). An empty `phone_number` clears it.
 */
export type OwnProfileRevisionRequest = {
    display_name?: (string | null);
    phone_number?: (string | null);
    preferred_language?: (InterfaceLanguage | null);
};

