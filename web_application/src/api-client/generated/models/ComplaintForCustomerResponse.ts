/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintStatus } from './ComplaintStatus';
export type ComplaintForCustomerResponse = {
    complaint_id: string;
    reference_number: string;
    complaint_title: string;
    complaint_description: string;
    status: ComplaintStatus;
    resolution_summary: (string | null);
    submitted_at: string;
};

