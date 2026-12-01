import createClient from "openapi-fetch";
import type { paths } from "./schema";

export function createApiClient(
  baseUrl: string,
  getAccessToken?: () => string | null,
  getExtraHeaders?: () => Record<string, string>,
) {
  const client = createClient<paths>({ baseUrl });

  client.use({
    onRequest({ request }) {
      const token = getAccessToken?.();
      if (token) {
        request.headers.set("Authorization", `Bearer ${token}`);
      }
      const extraHeaders = getExtraHeaders?.();
      if (extraHeaders) {
        for (const [key, value] of Object.entries(extraHeaders)) {
          if (value) {
            request.headers.set(key, value);
          }
        }
      }
      return request;
    },
  });

  return client;
}

export type { components, operations, paths } from "./schema";
