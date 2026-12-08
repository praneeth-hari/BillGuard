export type BillStatus =
  | "uploaded"
  | "queued"
  | "ocr"
  | "extracting"
  | "matching"
  | "checking"
  | "done"
  | "failed";

export type FlagSeverity = "overcharge" | "review" | "info" | "couldnt_verify";

export interface LineItem {
  id: number;
  line_no: number;
  raw_text: string;
  name: string;
  qty: string;
  unit_price: string;
  amount: string;
  mrp: string | null;
  batch: string | null;
  item_date: string | null;
  confidence: number;
  drug_id: number | null;
  match_score: number | null;
}

export interface ComparedValueEntry {
  key: string;
  label: string;
  value: string;
}

export interface FlagDisplay {
  title: string;
  summary: string;
  reference: string;
  calculation: string;
  amount_text: string;
  stale: boolean;
  values_compared?: ComparedValueEntry[];
}

export interface BillFlag {
  id: number;
  line_item_id: number | null;
  check: string;
  severity: FlagSeverity;
  amount: string | null;
  evidence: Record<string, unknown>;
  confidence: number;
  message: string;
  display?: FlagDisplay;
}

export interface BillResult {
  bill_id: string;
  status: BillStatus;
  shop_name?: string | null;
  bill_date?: string | null;
  checked_at?: string | null;
  ocr_confidence: number | null;
  total_billed: string | null;
  total_possible_overcharge: string | null;
  couldnt_verify_count: number;
  /** Newest NPPA ceiling list loaded on the server, and whether it is too old to accuse with. */
  ceiling_list_date?: string | null;
  ceiling_list_outdated?: boolean;
  line_items: LineItem[];
  flags: BillFlag[];
  created_at: string;
  expires_at: string;
}

export type ComplaintLanguage = "en" | "hi" | "te";

export type ComplaintTone = "polite" | "firm";

export interface ComplaintResponse {
  id: number;
  bill_id: string;
  language: ComplaintLanguage;
  body: string;
  created_at: string;
}
