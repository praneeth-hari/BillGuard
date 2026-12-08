/** Bill ids are unguessable URL-safe tokens from the API (e.g. "ALvnj5uc2IdB8pCa1nkrTA"). */
const PUBLIC_BILL_ID = /^[A-Za-z0-9_-]{16,32}$/;

export function isPublicBillId(value: unknown): value is string {
  return typeof value === "string" && PUBLIC_BILL_ID.test(value);
}

/** Short form for headings; the full id stays in the link. */
export function shortBillId(id: string): string {
  return id.slice(0, 6);
}
