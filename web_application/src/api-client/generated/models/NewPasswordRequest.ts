/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * Sets a new password with the token of a password reset link (FR-27).
 */
export type NewPasswordRequest = {
    password_reset_token: string;
    new_password: string;
};

