/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintForCustomerResponse } from './ComplaintForCustomerResponse';
import type { ComplaintForStaffResponse } from './ComplaintForStaffResponse';
export type ComplaintListingPageResponse = {
    complaints: (Array<ComplaintForStaffResponse> | Array<ComplaintForCustomerResponse>);
    total_count: number;
    page_number: number;
    page_size: number;
};

