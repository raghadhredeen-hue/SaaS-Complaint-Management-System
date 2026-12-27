/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintStatus } from './ComplaintStatus';
export type ComplaintStatusTransitionForCustomerResponse = {
    complaint_status_transition_id: string;
    previous_status: (ComplaintStatus | null);
    new_status: ComplaintStatus;
    changed_at: string;
};

