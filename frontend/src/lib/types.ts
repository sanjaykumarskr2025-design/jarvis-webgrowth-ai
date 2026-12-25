export interface User {
  id: number;
  email: string;
  full_name: string;
  is_active: boolean;
  role: "admin" | "user" | "analyst" | string;
  notification_preferences: Record<string, boolean>;
  ai_preferences: Record<string, unknown>;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface Website {
  id: number;
  owner_id: number;
  name: string;
  url: string;
  domain: string;
  description: string;
  is_verified: boolean;
  is_authorized_for_testing: boolean;
  status: string;
  last_http_status: number | null;
  last_response_time_ms: number | null;
  last_checked_at: string | null;
  tracking_key: string;
  created_at: string;
  updated_at: string;
}

export interface VerificationChallenge {
  id: number;
  website_id: number;
  method: string;
  token: string;
  verified: boolean;
  verified_at: string | null;
  last_error: string | null;
  instructions: string;
}

export interface DashboardSummary {
  metrics: {
    total_websites: number;
    online_websites: number;
    total_genuine_visitors: number;
    organic_traffic: number;
    referral_traffic: number;
    conversions: number;
    conversion_rate: number;
    avg_response_time_ms: number | null;
    avg_seo_score: number | null;
    automated_test_events: number;
    load_test_events?: number;
    total_test_executions: number;
  };
  recent_executions: Array<{
    id: number;
    job_id: number;
    website_id: number;
    status: string;
    duration_ms: number | null;
    is_test_traffic: boolean;
    summary: string;
    created_at: string;
  }>;
  recommendations: string[];
  data_integrity_note: string;
}

export interface BrowserTestJob {
  id: number;
  website_id: number;
  website_name: string;
  website_domain: string;
  name: string;
  target_path: string;
  scenario: string;
  viewport_width: number;
  viewport_height: number;
  device_profile: string;
  schedule_cron: string | null;
  timeout_seconds: number;
  is_active: boolean;
  last_run_at: string | null;
  created_at: string;
}

export interface TestResult {
  id: number;
  check_name: string;
  category: string;
  status: string;
  message: string;
  metric_value: number | null;
  metric_unit: string | null;
}

export interface BrowserTestExecution {
  id: number;
  job_id: number;
  website_id: number;
  status: string;
  engine: string;
  is_test_traffic: boolean;
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number | null;
  http_status: number | null;
  pages_checked: number;
  errors_found: number;
  logs: Array<{ timestamp: string; level: string; message: string }>;
  summary: string;
  cancel_requested: boolean;
  created_at: string;
  results: TestResult[];
}

export interface TrafficClassification {
  label: string;
  confidence_score: number;
  quality_score: number;
  is_anomaly: boolean;
  model_version: string;
  reasons: string[];
}

export interface TrafficEvent {
  id: number;
  website_id: number;
  session_id: string;
  is_test_traffic: boolean;
  data_source: string;
  source_channel: string;
  referrer: string;
  landing_page: string;
  device_category: string;
  country: string;
  duration_seconds: number;
  pages_viewed: number;
  is_conversion: boolean;
  conversion_event: string | null;
  request_rate_per_min: number;
  created_at: string;
  classification: TrafficClassification | null;
}

export interface TrafficSummary {
  genuine_events_analyzed: number;
  automated_test_events_separated: number;
  classification_counts: Record<string, number>;
  anomalies_detected: number;
  avg_session_quality: number | null;
  disclaimer: string;
}

export interface SEOReport {
  id: number;
  website_id: number;
  audited_url: string;
  overall_score: number;
  title: string | null;
  title_length: number;
  meta_description: string | null;
  meta_description_length: number;
  headings_summary: Record<string, number>;
  images_missing_alt: number;
  total_links: number;
  broken_links: Array<{ url: string; status: number }>;
  has_robots_txt: boolean;
  has_sitemap_xml: boolean;
  response_time_ms: number;
  page_size_kb: number;
  keyword_suggestions: Array<{ keyword: string; occurrences: number; priority: string }>;
  issues: Array<{ severity: string; code: string; message: string }>;
  recommendations: Array<{ category: string; action: string }>;
  created_at: string;
}

export interface AIConversation {
  id: number;
  website_id: number | null;
  title: string;
  provider: string;
  model_name: string;
  created_at: string;
  updated_at: string;
  messages: Array<{
    id: number;
    role: string;
    content: string;
    provider_used: string | null;
    created_at: string;
  }>;
}

export interface AIStatus {
  ollama_base_url: string;
  ollama_model: string;
  cloud_configured: boolean;
  cloud_model: string | null;
  local_analyst_available: boolean;
}

export interface AnalyticsReport {
  period_days: number;
  total_genuine_events: number;
  total_conversions: number;
  total_test_events_separated: number;
  trends: Array<{
    date: string;
    genuine_visitors: number;
    conversions: number;
    automated_test_events: number;
  }>;
  source_breakdown: Array<{ name: string; value: number }>;
  device_breakdown: Array<{ name: string; value: number }>;
  country_breakdown: Array<{ name: string; value: number }>;
  top_landing_pages: Array<{ page: string; visits: number }>;
  classification_breakdown: Array<{ label: string; count: number }>;
  data_integrity_note: string;
}

export interface NotificationItem {
  id: number;
  website_id: number | null;
  category: string;
  severity: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface AuditLogItem {
  id: number;
  user_id: number | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  ip_address: string | null;
  details: Record<string, unknown>;
  created_at: string;
}
