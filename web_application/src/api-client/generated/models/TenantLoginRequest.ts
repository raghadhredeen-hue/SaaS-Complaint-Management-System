/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { LoginPortal } from './LoginPortal';
/**
 * The organization's login (`POST /auth/login`): the page may name itself (`login_portal.py`). The platform login does not.
 */
export type TenantLoginRequest = {
    email: string;
    password: string;
    login_portal?: (LoginPortal | null);
};

