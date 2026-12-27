/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * The same for any address: when the next link may be asked for, and how many are left before the 24-hour wait.
 */
export type PasswordResetLinkAllowanceResponse = {
    next_request_allowed_at: string;
    links_left: number;
};

