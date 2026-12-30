/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintStatus } from './ComplaintStatus';
import type { DepartmentRoutingState } from './DepartmentRoutingState';
import type { ExtractedComplaintDetailResponse } from './ExtractedComplaintDetailResponse';
import type { PossibleDuplicateOfResponse } from './PossibleDuplicateOfResponse';
import type { PriorityAssignmentState } from './PriorityAssignmentState';
export type ComplaintForStaffResponse = {
    complaint_id: string;
    reference_number: string;
    complaint_title: string;
    complaint_description: string;
    status: ComplaintStatus;
    resolution_summary: (string | null);
    submitted_at: string;
    customer_account_id: string;
    department_routing_state: DepartmentRoutingState;
    department_id: (string | null);
    priority_assignment_state: PriorityAssignmentState;
    priority_level_id: (string | null);
    assigned_employee_account_id: (string | null);
    due_date: (string | null);
    is_overdue?: boolean;
    extracted_complaint_details?: (Array<ExtractedComplaintDetailResponse> | null);
    possible_duplicate_of?: (PossibleDuplicateOfResponse | null);
    complaint_type_id?: (string | null);
};

