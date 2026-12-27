/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { AccessTokenResponse } from '../models/AccessTokenResponse';
import type { AuthenticatedAccountResponse } from '../models/AuthenticatedAccountResponse';
import type { CustomerRegistrationRequest } from '../models/CustomerRegistrationRequest';
import type { LoginRequest } from '../models/LoginRequest';
import type { LoginResponse } from '../models/LoginResponse';
import type { NewPasswordRequest } from '../models/NewPasswordRequest';
import type { OwnProfileRevisionRequest } from '../models/OwnProfileRevisionRequest';
import type { PasswordChangeRequest } from '../models/PasswordChangeRequest';
import type { PasswordResetLinkAllowanceResponse } from '../models/PasswordResetLinkAllowanceResponse';
import type { PasswordResetLinkRequest } from '../models/PasswordResetLinkRequest';
import type { PlatformLoginResponse } from '../models/PlatformLoginResponse';
import type { TenantLoginRequest } from '../models/TenantLoginRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class AuthenticationService {
    /**
     * Log In
     * @returns LoginResponse Successful Response
     * @throws ApiError
     */
    public static logIn({
        requestBody,
    }: {
        requestBody: TenantLoginRequest,
    }): CancelablePromise<LoginResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/auth/login',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Log In Super Admin
     * The super admin's login (FR-01): a platform token, accepted by the `/platform` routes only.
     * @returns PlatformLoginResponse Successful Response
     * @throws ApiError
     */
    public static logInSuperAdmin({
        requestBody,
    }: {
        requestBody: LoginRequest,
    }): CancelablePromise<PlatformLoginResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/platform/auth/login',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Respond With Authenticated Account
     * @returns AuthenticatedAccountResponse Successful Response
     * @throws ApiError
     */
    public static getAuthenticatedAccount(): CancelablePromise<AuthenticatedAccountResponse> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/me',
        });
    }
    /**
     * Revise Own Profile
     * @returns AuthenticatedAccountResponse Successful Response
     * @throws ApiError
     */
    public static reviseOwnProfile({
        requestBody,
    }: {
        requestBody: OwnProfileRevisionRequest,
    }): CancelablePromise<AuthenticatedAccountResponse> {
        return __request(OpenAPI, {
            method: 'PATCH',
            url: '/api/v1/me',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Change Own Password
     * The other devices are logged out; this one keeps working with the returned token.
     * @returns AccessTokenResponse Successful Response
     * @throws ApiError
     */
    public static changeOwnPassword({
        requestBody,
    }: {
        requestBody: PasswordChangeRequest,
    }): CancelablePromise<AccessTokenResponse> {
        return __request(OpenAPI, {
            method: 'PUT',
            url: '/api/v1/me/password',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Register Customer
     * Creates a customer account and logs it in; a welcome email goes to the address (409 if it is taken).
     * 429 after 5 accepted registrations from one network address in an hour (`registration_limit.py`).
     * @returns LoginResponse Successful Response
     * @throws ApiError
     */
    public static registerCustomer({
        requestBody,
    }: {
        requestBody: CustomerRegistrationRequest,
    }): CancelablePromise<LoginResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/customer-registrations',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Request Password Reset
     * 202 with the next allowed time, or 429 when it is too soon; the same for any address, known or not.
     * The link is emailed only if the address belongs to an active account.
     * @returns PasswordResetLinkAllowanceResponse Successful Response
     * @throws ApiError
     */
    public static requestPasswordReset({
        requestBody,
    }: {
        requestBody: PasswordResetLinkRequest,
    }): CancelablePromise<PasswordResetLinkAllowanceResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/auth/password-reset-requests',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Reset Password
     * @returns void
     * @throws ApiError
     */
    public static resetPassword({
        requestBody,
    }: {
        requestBody: NewPasswordRequest,
    }): CancelablePromise<void> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/auth/password-resets',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
