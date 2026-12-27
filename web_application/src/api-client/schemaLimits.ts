import {
  $EmployeeAccountCreationRequest,
  $NewPasswordRequest,
  $RoleDefinitionRequest,
  $TenantCreationRequest,
  $TenantRegistrationRejectionRequest,
} from "./generated";

/**
 * Field length limits, read from the OpenAPI schema the client is generated from.
 * Core Service defines each limit once; the UI never repeats the numbers, so a
 * changed limit reaches the forms with the next `npm run generate-api-client`.
 *
 * Sprint 1 (account management): the limits of the account forms only. The other forms' limits return with their
 * schemas (Sprints 2 to 6).
 */
type FieldSchema = {
  readonly maxLength?: number;
  readonly minLength?: number;
  readonly contains?: readonly object[];
};

/** A plain string field has `maxLength`; an optional one (`string | null`) has it inside `contains`. */
function maximumLengthOf(field: FieldSchema): number | undefined {
  return field.maxLength ?? field.contains?.map((option) => maximumLengthOf(option as FieldSchema)).find((limit) => limit !== undefined);
}

export const fieldLimits = {
  employeeDisplayName: maximumLengthOf($EmployeeAccountCreationRequest.properties.display_name),
  email: maximumLengthOf($EmployeeAccountCreationRequest.properties.email),
  roleName: maximumLengthOf($RoleDefinitionRequest.properties.name_ar),
  tenantName: maximumLengthOf($TenantCreationRequest.properties.display_name),
  tenantSlug: maximumLengthOf($TenantCreationRequest.properties.tenant_slug),
  passwordMinimum: ($NewPasswordRequest.properties.new_password as FieldSchema).minLength,
  rejectionReason: maximumLengthOf($TenantRegistrationRejectionRequest.properties.reason),
};
