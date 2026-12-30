/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintEscalationResponse = {
    properties: {
        complaint_escalation_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        escalated_by_account_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        escalated_by_display_name: {
            type: 'string',
            isRequired: true,
        },
        escalation_reason: {
            type: 'string',
            isRequired: true,
        },
        escalated_at: {
            type: 'string',
            isRequired: true,
            format: 'date-time',
        },
    },
} as const;
