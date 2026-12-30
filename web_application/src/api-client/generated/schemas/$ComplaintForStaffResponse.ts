/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintForStaffResponse = {
    properties: {
        complaint_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        reference_number: {
            type: 'string',
            isRequired: true,
        },
        complaint_title: {
            type: 'string',
            isRequired: true,
        },
        complaint_description: {
            type: 'string',
            isRequired: true,
        },
        status: {
            type: 'ComplaintStatus',
            isRequired: true,
        },
        resolution_summary: {
            type: 'any-of',
            contains: [{
                type: 'string',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        submitted_at: {
            type: 'string',
            isRequired: true,
            format: 'date-time',
        },
        customer_account_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        department_routing_state: {
            type: 'DepartmentRoutingState',
            isRequired: true,
        },
        department_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        priority_assignment_state: {
            type: 'PriorityAssignmentState',
            isRequired: true,
        },
        priority_level_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        assigned_employee_account_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        due_date: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'date',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        is_overdue: {
            type: 'boolean',
        },
        extracted_complaint_details: {
            type: 'any-of',
            contains: [{
                type: 'array',
                contains: {
                    type: 'ExtractedComplaintDetailResponse',
                },
            }, {
                type: 'null',
            }],
        },
        possible_duplicate_of: {
            type: 'any-of',
            contains: [{
                type: 'PossibleDuplicateOfResponse',
            }, {
                type: 'null',
            }],
        },
        complaint_type_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
        },
    },
} as const;
