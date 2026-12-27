/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { InterfaceLanguage } from './InterfaceLanguage';
/**
 * A customer creates their own account (FR-38). The language is the one the page is shown in.
 */
export type CustomerRegistrationRequest = {
    display_name: string;
    email: string;
    phone_number?: string;
    password: string;
    preferred_language: InterfaceLanguage;
};

