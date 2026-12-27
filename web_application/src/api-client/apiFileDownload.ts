import { ApiError, OpenAPI } from "./generated";
import type { ApiRequestOptions } from "./generated/core/ApiRequestOptions";

/**
 * Saves a file an API route answers with (a complaint's attachment, FR-30), under the name given.
 * The generated client reads every answer that is not JSON as text, which breaks a binary file, so
 * files are fetched here, with the same token and tenant header as every other call
 * (`configureApiHttpClient`). A refusal throws the same `ApiError`, so `apiErrorCode` reads it.
 */
export async function downloadApiFile(url: string, fileName: string): Promise<void> {
  const options: ApiRequestOptions = { method: "GET", url };
  const token = typeof OpenAPI.TOKEN === "function" ? await OpenAPI.TOKEN(options) : OpenAPI.TOKEN;
  const headers = typeof OpenAPI.HEADERS === "function" ? await OpenAPI.HEADERS(options) : (OpenAPI.HEADERS ?? {});
  const response = await fetch(`${OpenAPI.BASE}${url}`, {
    headers: { ...headers, ...(token ? { Authorization: `Bearer ${token}` } : {}) },
  });
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => undefined);
    throw new ApiError(options, { url, ok: false, status: response.status, statusText: response.statusText, body }, response.statusText);
  }
  const objectUrl = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = fileName;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(objectUrl), 0);
}
