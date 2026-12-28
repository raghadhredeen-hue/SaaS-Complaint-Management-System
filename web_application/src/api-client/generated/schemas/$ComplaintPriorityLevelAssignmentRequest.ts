/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintPriorityLevelAssignmentRequest = {
    description: `The tenant admin, or an employee they delegated, sets the complaint's priority level by hand (FR-13, FR-14).`,
    properties: {
        priority_level_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
    },
} as const;
