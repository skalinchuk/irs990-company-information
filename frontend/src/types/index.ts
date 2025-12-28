/**
 * Type definitions for the IRS 990 Company Information API
 */

export interface DeltaInfo {
  current_value: number;
  previous_value: number | null;
  absolute_change: number | null;
  percentage_change: number | null;
}

export interface DeltaInfoInt {
  current_value: number;
  previous_value: number | null;
  absolute_change: number | null;
  percentage_change: number | null;
}

export interface KeyPersonnel {
  id: number;
  full_name: string;
  title: string;
  compensation: number | null;
  hours_per_week: number | null;
}

export interface ExpenseCategory {
  id: number;
  category_name: string;
  amount: number;
  tax_year: number;
}

export interface CompanyListItem {
  id: number;
  ein: string;
  name: string;
  website: string | null;
  mission: string | null;
  tax_year: number;
  revenue: DeltaInfo;
  expenses: DeltaInfo;
  assets: DeltaInfo;
  employees: DeltaInfoInt;
}

export interface PaginationMeta {
  page: number;
  per_page: number;
  total_items: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface CompanyListResponse {
  items: CompanyListItem[];
  meta: PaginationMeta;
}

export interface CompanyDetail extends CompanyListItem {
  key_personnel: KeyPersonnel[];
  expense_categories: ExpenseCategory[];
  financial_status: 'Profitable' | 'Scaling' | 'Unknown';
  staffing_signal: 'Growing' | 'Stable' | 'Shrinking' | 'Unknown';
}

export type SortColumn = 'revenue' | 'expenses' | 'assets' | 'employees' | 'name';
export type SortOrder = 'asc' | 'desc';

export interface CompanyQueryParams {
  page?: number;
  per_page?: number;
  search?: string;
  sort_by?: SortColumn;
  sort_order?: SortOrder;
}

// Admin types
export type JobStatus = 'pending' | 'processing' | 'completed' | 'failed';

export interface LogEntry {
  timestamp: string;
  level: string;
  message: string;
}

export interface FileError {
  timestamp: string;
  filename: string;
  error: string;
}

export interface DatasetJob {
  id: number;
  url: string;
  status: JobStatus;
  celery_task_id: string | null;
  files_total: number;
  files_processed: number;
  files_failed: number;
  companies_created: number;
  companies_updated: number;
  progress_percentage: number;
  logs: LogEntry[] | null;
  file_errors: FileError[] | null;
  result_message: string | null;
  errors: { items: Array<{ filename: string; error: string }>; total: number } | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  duration_seconds: number | null;
}

export interface JobListResponse {
  items: DatasetJob[];
  total: number;
}

export interface JobCreateResponse {
  id: number;
  status: string;
  message: string;
}

export interface AdminStats {
  jobs_by_status: Record<JobStatus, number>;
  total_files_processed: number;
  total_companies_created: number;
  total_companies_updated: number;
}
