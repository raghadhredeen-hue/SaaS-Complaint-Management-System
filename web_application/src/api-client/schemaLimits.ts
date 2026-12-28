import {
  $ComplaintFormFieldInput,
  $ComplaintSubmissionRequest,
  $ComplaintTypeDefinitionRequest,
  $DepartmentDefinitionRequest,
  $EmployeeAccountCreationRequest,
  $NewPasswordRequest,
  $PriorityLevelDefinitionRequest,
  $RoleDefinitionRequest,
  $SubscriptionPlanDefinitionRequest,
  $TenantCreationRequest,
  $TenantRegistrationRejectionRequest,
} from "./generated";

/**
 * Field length limits, read from the OpenAPI schema the client is generated from.
 * Core Service defines each limit once; the UI never repeats the numbers, so a
 * changed limit reaches the forms with the next `npm run generate-api-client`.
 *
 * Sprint 4 (automatic analysis): the limits of the forms of Sprints 1 to 4. The status reason, resolution, comment,
 * escalation and rating limits return with their schemas (Sprints 5 and 6).
 */
type FieldSchema = {
  readonly maxLength?: number;
  readonly minLength?: number;
  readonly maximum?: number;
  readonly contains?: readonly object[];
};

/** A plain string field has `maxLength`; an optional one (`string | null`) has it inside `contains`. */
function maximumLengthOf(field: FieldSchema): number | undefined {
  return field.maxLength ?? field.contains?.map((option) => maximumLengthOf(option as FieldSchema)).find((limit) => limit !== undefined);
}

/** The largest number a field takes; inside `contains` for a number that may be null ("no limit"). */
function maximumOf(field: FieldSchema): number | undefined {
  return field.maximum ?? field.contains?.map((option) => maximumOf(option as FieldSchema)).find((limit) => limit !== undefined);
}

export const fieldLimits = {
  complaintTitle: maximumLengthOf($ComplaintSubmissionRequest.properties.complaint_title),
  complaintDescription: maximumLengthOf($ComplaintSubmissionRequest.properties.complaint_description),
  formFieldLabel: maximumLengthOf($ComplaintFormFieldInput.properties.label_ar),
  dueWithinDaysMaximum: maximumOf($PriorityLevelDefinitionRequest.properties.due_within_days),
  priorityLevelName: maximumLengthOf($PriorityLevelDefinitionRequest.properties.name_ar),
  departmentName: maximumLengthOf($DepartmentDefinitionRequest.properties.name_ar),
  departmentDescription: maximumLengthOf($DepartmentDefinitionRequest.properties.description),
  complaintTypeName: maximumLengthOf($ComplaintTypeDefinitionRequest.properties.name_ar),
  employeeDisplayName: maximumLengthOf($EmployeeAccountCreationRequest.properties.display_name),
  email: maximumLengthOf($EmployeeAccountCreationRequest.properties.email),
  roleName: maximumLengthOf($RoleDefinitionRequest.properties.name_ar),
  tenantName: maximumLengthOf($TenantCreationRequest.properties.display_name),
  tenantSlug: maximumLengthOf($TenantCreationRequest.properties.tenant_slug),
  passwordMinimum: ($NewPasswordRequest.properties.new_password as FieldSchema).minLength,
  subscriptionPlanName: maximumLengthOf($SubscriptionPlanDefinitionRequest.properties.name_ar),
  planLimitMaximum: maximumOf($SubscriptionPlanDefinitionRequest.properties.max_active_employee_accounts),
  rejectionReason: maximumLengthOf($TenantRegistrationRejectionRequest.properties.reason),
};
