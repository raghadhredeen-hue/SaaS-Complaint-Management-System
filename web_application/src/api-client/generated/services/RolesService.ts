/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PermissionCode } from '../models/PermissionCode';
import type { RoleDefinitionRequest } from '../models/RoleDefinitionRequest';
import type { RoleResponse } from '../models/RoleResponse';
import type { RoleRevisionRequest } from '../models/RoleRevisionRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class RolesService {
    /**
     * List Roles
     * @returns RoleResponse Successful Response
     * @throws ApiError
     */
    public static listRoles(): CancelablePromise<Array<RoleResponse>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/roles',
        });
    }
    /**
     * Define Role
     * @returns RoleResponse Successful Response
     * @throws ApiError
     */
    public static defineRole({
        requestBody,
    }: {
        requestBody: RoleDefinitionRequest,
    }): CancelablePromise<RoleResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/roles',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * List Permission Codes
     * The permissions a role may hold: the employee's own.
     * @returns PermissionCode Successful Response
     * @throws ApiError
     */
    public static listPermissionCodes(): CancelablePromise<Array<PermissionCode>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/permission-codes',
        });
    }
    /**
     * Revise Role
     * @returns RoleResponse Successful Response
     * @throws ApiError
     */
    public static reviseRole({
        roleId,
        requestBody,
    }: {
        roleId: string,
        requestBody: RoleRevisionRequest,
    }): CancelablePromise<RoleResponse> {
        return __request(OpenAPI, {
            method: 'PATCH',
            url: '/api/v1/roles/{role_id}',
            path: {
                'role_id': roleId,
            },
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Delete Role
     * @returns void
     * @throws ApiError
     */
    public static deleteRole({
        roleId,
    }: {
        roleId: string,
    }): CancelablePromise<void> {
        return __request(OpenAPI, {
            method: 'DELETE',
            url: '/api/v1/roles/{role_id}',
            path: {
                'role_id': roleId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
