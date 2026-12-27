/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DepartmentDefinitionRequest } from '../models/DepartmentDefinitionRequest';
import type { DepartmentResponse } from '../models/DepartmentResponse';
import type { DepartmentRevisionRequest } from '../models/DepartmentRevisionRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class DepartmentsService {
    /**
     * List Departments
     * @returns DepartmentResponse Successful Response
     * @throws ApiError
     */
    public static listDepartments({
        includeInactive = false,
    }: {
        includeInactive?: boolean,
    }): CancelablePromise<Array<DepartmentResponse>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/departments',
            query: {
                'include_inactive': includeInactive,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Define Department
     * @returns DepartmentResponse Successful Response
     * @throws ApiError
     */
    public static defineDepartment({
        requestBody,
    }: {
        requestBody: DepartmentDefinitionRequest,
    }): CancelablePromise<DepartmentResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/departments',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Revise Department
     * @returns DepartmentResponse Successful Response
     * @throws ApiError
     */
    public static reviseDepartment({
        departmentId,
        requestBody,
    }: {
        departmentId: string,
        requestBody: DepartmentRevisionRequest,
    }): CancelablePromise<DepartmentResponse> {
        return __request(OpenAPI, {
            method: 'PATCH',
            url: '/api/v1/departments/{department_id}',
            path: {
                'department_id': departmentId,
            },
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
