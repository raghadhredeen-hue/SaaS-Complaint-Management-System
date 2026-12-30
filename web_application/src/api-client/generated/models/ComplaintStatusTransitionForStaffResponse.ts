/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintStatus } from './ComplaintStatus';
export type ComplaintStatusTransitionForStaffResponse = {
    complaint_status_transition_id: string;
    previous_status: (ComplaintStatus | null);
    new_status: ComplaintStatus;
    changed_by_account_id: string;
    changed_by_display_name: (string | null);
    changed_at: string;
    transition_reason: (string | null);
};

