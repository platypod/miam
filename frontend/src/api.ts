export interface Me { id: string; name: string; email: string | null; is_admin: boolean; language: 'fr' | 'en'; local: boolean }
export interface AuthConfig { oidc: boolean; oidc_name: string; local: boolean; setup_required: boolean }
export interface Household { id: string; name: string; role: 'owner' | 'member' }
export interface Member { id: string; name: string; role: 'owner' | 'member' }
export interface Linked { id: string; name: string }
export interface Invitation { id: string; kind: 'member' | 'link'; expires_at: string }
export interface Recipe { id: string; title: string; notes: string; source_url: string | null; shared_by: string | null }
export interface AdminAccount { id: string; name: string; email: string | null; is_admin: boolean; disabled: boolean; local: boolean }

/** `code` is a key under `errors` in i18n.ts. */
export class ApiError extends Error {
  constructor(readonly code: string, readonly status: number) { super(code) }
}

export async function api<T = void>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: { 'X-Miam': '1', ...(body === undefined ? {} : { 'Content-Type': 'application/json' }) },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError('offline', 0)
  }
  const data = response.status === 204 ? undefined : await response.json().catch(() => undefined)
  if (!response.ok) {
    throw new ApiError(typeof data?.detail === 'string' ? data.detail : response.status === 422 ? 'invalid' : 'unknown', response.status)
  }
  return data as T
}
