/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EmployeeAccountCreationRequest } from '../models/EmployeeAccountCreationRequest';
import type { EmployeeAccountResponse } from '../models/EmployeeAccountResponse';
import type { EmployeeAccountRevisionRequest } from '../models/EmployeeAccountRevisionRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class EmployeesService {
    /**
     * List Employee Accounts
     * The active employees (what the pickers list); with `include_inactive`, the deactivated ones too.
     * @returns EmployeeAccountResponse Successful Response
     * @throws ApiError
     */
    public static listEmployeeAccounts({
        includeInactive = false,
    }: {
        includeInactive?: boolean,
    }): CancelablePromise<Array<EmployeeAccountResponse>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/employees',
            query: {
                'include_inactive': includeInactive,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Create Employee Account
     * Creates an active employee; a link to set their password is emailed to them (409 if the email is taken).
     * @returns EmployeeAccountResponse Successful Response
     * @throws ApiError
     */
    public static createEmployeeAccount({
        requestBody,
    }: {
        requestBody: EmployeeAccountCreationRequest,
    }): CancelablePromise<EmployeeAccountResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/employees',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Revise Employee Account
     * Changes the name, the department or the language. The email cannot be changed.
     * @returns EmployeeAccountResponse Successful Response
     * @throws ApiError
     */
    public static reviseEmployeeAccount({
        employeeAccountId,
        requestBody,
    }: {
        employeeAccountId: string,
        requestBody: EmployeeAccountRevisionRequest,
    }): CancelablePromise<EmployeeAccountResponse> {
        return __request(OpenAPI, {
            method: 'PATCH',
            url: '/api/v1/employees/{employee_account_id}',
            path: {
                'employee_account_id': employeeAccountId,
            },
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Deactivate Employee Account
     * They can no longer log in and their open sessions end; their delegations are removed.
     * 409 `employee_has_unclosed_assigned_complaints` while a complaint that is not closed is assigned to them.
     * @returns EmployeeAccountResponse Successful Response
     * @throws ApiError
     */
    public static deactivateEmployeeAccount({
        employeeAccountId,
    }: {
        employeeAccountId: string,
    }): CancelablePromise<EmployeeAccountResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/employees/{employee_account_id}/deactivation',
            path: {
                'employee_account_id': employeeAccountId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Reactivate Employee Account
     * They log in again with their old password (409 `active_employee_account_limit_reached` when the plan is full).
     * @returns EmployeeAccountResponse Successful Response
     * @throws ApiError
     */
    public static reactivateEmployeeAccount({
        employeeAccountId,
    }: {
        employeeAccountId: string,
    }): CancelablePromise<EmployeeAccountResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/employees/{employee_account_id}/reactivation',
            path: {
                'employee_account_id': employeeAccountId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
