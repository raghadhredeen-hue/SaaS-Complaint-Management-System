/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PermissionDelegationGrantRequest } from '../models/PermissionDelegationGrantRequest';
import type { PermissionDelegationResponse } from '../models/PermissionDelegationResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class PermissionDelegationsService {
    /**
     * List Permission Delegations
     * @returns PermissionDelegationResponse Successful Response
     * @throws ApiError
     */
    public static listPermissionDelegations(): CancelablePromise<Array<PermissionDelegationResponse>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/permission-delegations',
        });
    }
    /**
     * Grant Delegated Permission
     * @returns PermissionDelegationResponse Successful Response
     * @throws ApiError
     */
    public static grantDelegatedPermission({
        requestBody,
    }: {
        requestBody: PermissionDelegationGrantRequest,
    }): CancelablePromise<PermissionDelegationResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/permission-delegations',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Revoke Delegated Permission
     * @returns void
     * @throws ApiError
     */
    public static revokeDelegatedPermission({
        permissionDelegationId,
    }: {
        permissionDelegationId: string,
    }): CancelablePromise<void> {
        return __request(OpenAPI, {
            method: 'DELETE',
            url: '/api/v1/permission-delegations/{permission_delegation_id}',
            path: {
                'permission_delegation_id': permissionDelegationId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
