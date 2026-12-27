/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintFormFieldResponse } from './ComplaintFormFieldResponse';
/**
 * The published form; without one, no version and no fields (a complaint is its title and description).
 */
export type ComplaintFormResponse = {
    complaint_form_version_id: (string | null);
    version_number: (number | null);
    published_at: (string | null);
    fields: Array<ComplaintFormFieldResponse>;
    maximum_fields: number;
};

