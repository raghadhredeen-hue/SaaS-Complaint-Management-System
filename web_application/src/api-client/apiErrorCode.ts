import { ApiError } from "./generated";

/** The `error_code` Core Service answers with (`ApiErrorCode`), or "unknown". The UI translates it. */
export function apiErrorCode(error: unknown): string {
  if (error instanceof ApiError) {
    const body = error.body as { error_code?: string } | undefined;
    if (body?.error_code) return body.error_code;
    if (error.status === 422) return "request_invalid";
  }
  return "unknown";
}

/** The `details` of a refusal (for example when a new attempt is allowed), or an empty object. */
export function apiErrorDetails(error: unknown): Record<string, unknown> {
  if (error instanceof ApiError) {
    const body = error.body as { details?: Record<string, unknown> } | undefined;
    if (body?.details) return body.details;
  }
  return {};
}

export function isAuthenticationRequired(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401;
}
