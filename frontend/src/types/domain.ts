export interface OrderSummary {
  id: string;
  merchant_name: string;
  external_order_id: string | null;
  invoice_number: string | null;
  order_date: string | null;
  total_amount_minor: number;
  currency: string;
  status: string;
}

export interface PurchaseItem {
  id: string;
  order_id: string;
  product_name: string;
  brand: string | null;
  model_number: string | null;
  category: string;
  quantity: number;
  unit_price_minor: number;
  total_price_minor: number;
  currency: string;
  serial_number: string | null;
  delivery_date: string | null;
  ownership_status: string;
  notes: string | null;
  created_at: string;
  order: OrderSummary | null;
}

export interface DocumentExtraction {
  id: string;
  extracted_fields: Record<string, unknown>;
  confidence_scores: Record<string, number>;
  extraction_version: string;
  validation_status: string;
  created_at: string;
}

export interface DocumentRecord {
  id: string;
  document_type: string;
  original_filename: string;
  file_hash: string;
  mime_type: string;
  file_size_bytes: number;
  extraction_status: string;
  duplicate_of_id: string | null;
  created_at: string;
  extractions: DocumentExtraction[];
}

export interface RefundRecord {
  id: string;
  merchant_name: string;
  expected_amount_minor: number;
  currency: string;
  initiation_date: string;
  expected_settlement_date: string | null;
  external_reference: string | null;
  status: string;
  created_at: string;
}

export interface RefundMatchRecord {
  id: string;
  refund_id: string;
  transaction_id: string;
  matched_amount_minor: number;
  confidence_score: number;
  matching_method: string;
  verification_status: string;
  created_at: string;
}

export interface WarrantyRecord {
  id: string;
  purchase_item_id: string;
  provider: string;
  warranty_type: string;
  start_date: string;
  end_date: string;
  coverage: string[];
  exclusions: string[];
  verification_status: string;
}

export interface PolicyRecord {
  id: string;
  merchant_name: string;
  policy_type: string;
  product_category: string;
  verification_status: string;
  rules: Array<{
    id: string;
    rule_type: string;
    structured_rule: {
      window_days: number;
      deadline_from: string;
      replacement_allowed: boolean;
      refund_allowed: boolean;
      exceptions: string[];
    };
  }>;
}

export interface ReturnEligibility {
  eligibility_status: string;
  return_allowed: boolean | null;
  replacement_allowed: boolean | null;
  deadline: string | null;
  days_remaining: number | null;
  exceptions: string[];
  reason: string;
}

export interface ReturnRequestRecord {
  id: string;
  purchase_item_id: string;
  requested_quantity: number;
  request_date: string;
  reason: string;
  status: string;
  deadline: string | null;
  created_at: string;
}

export interface SupportCaseRecord {
  id: string;
  purchase_item_id: string;
  issue_description: string;
  draft_message: string;
  checklist: string[];
  evidence_refs: Array<{ type: string; id: string; label: string }>;
  status: string;
  created_at: string;
}

export interface NotificationRecord {
  id: string;
  notification_type: string;
  title: string;
  body: string;
  scheduled_at: string;
  delivery_status: string;
  read_at: string | null;
}

export interface AnalyticsOverview {
  currency: string;
  total_purchases: number;
  total_value_minor: number;
  active_warranties: number;
  expiring_warranties: number;
  pending_refunds_minor: number;
  reconciled_refunds_minor: number;
  open_returns: number;
  unread_notifications: number;
  by_category: Array<{ category: string; count: number; total_minor: number }>;
}
