/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * Only the fields sent are changed. A limit sent as null becomes "no limit"; `is_default` accepts true only.
 */
export type SubscriptionPlanRevisionRequest = {
    name_ar?: (string | null);
    name_en?: (string | null);
    max_active_employee_accounts?: (number | null);
    max_complaints_per_month?: (number | null);
    is_default?: (boolean | null);
};

