export interface UserPreferences {
  notification_preferences: Record<string, boolean>;
  reminder_preferences: {
    return_days_before: number[];
    warranty_days_before: number[];
    refund_overdue_days: number;
  };
  privacy_preferences: {
    allow_llm_document_processing: boolean;
    redact_pii_before_llm: boolean;
  };
  updated_at: string;
}

export interface User {
  id: string;
  email: string;
  display_name: string;
  is_email_verified: boolean;
  is_active: boolean;
  timezone: string;
  preferred_currency: string;
  created_at: string;
  preferences: UserPreferences | null;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface HealthResponse {
  status: string;
  database: string;
  redis: string;
}
