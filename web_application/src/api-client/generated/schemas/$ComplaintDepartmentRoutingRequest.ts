/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintDepartmentRoutingRequest = {
    description: `The tenant admin routes the complaint to an active department by hand (FR-14).`,
    properties: {
        department_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
    },
} as const;
