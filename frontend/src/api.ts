import type { Lang } from "./i18n/types";
import type { BillResult, ComplaintLanguage, ComplaintResponse, ComplaintTone } from "./types";

const API_BASE = (import.meta.env.VITE_API_URL ?? "").replace(/\/+$/, "");

function apiUrl(path: string): string {
  return `${API_BASE}${path}`;
}

async function parseError(res: Response): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.detail === "string") {
      return data.detail;
    }
  } catch {
    // ignore JSON parse failure
  }
  return `Request failed (${res.status})`;
}

export async function uploadBill(file: File): Promise<{ bill_id: string; status: string }> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(apiUrl("/bills"), {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json();
}

export async function getBill(billId: string, lang: Lang = "en"): Promise<BillResult> {
  const res = await fetch(apiUrl(`/bills/${encodeURIComponent(billId)}?lang=${lang}`));
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json();
}

export async function generateComplaint(
  billId: string,
  language: ComplaintLanguage,
  tone: ComplaintTone = "polite",
): Promise<ComplaintResponse> {
  const res = await fetch(apiUrl(`/bills/${encodeURIComponent(billId)}/complaint`), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ language, tone }),
  });
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json();
}
