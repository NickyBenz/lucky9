export type CarStatus = "in_use" | "idle" | "detailing";

export interface Car {
  car_id: string;
  plate: string;
  make: string;
  model: string;
  year: number;
  colour: string;
  odometer_km: number;
  status: CarStatus;
  assigned_driver_id: string | null;
  detailer_id: string | null;
  active_work_order_id: string | null;
  location: string;
  lat: number;
  lng: number;
  speed_kmh: number | null;
  last_cleaned_at: string;
  last_serviced_at: string;
  next_clean_due: string;
  next_service_due: string;
  last_service_cost_hkd: number;
  telemetry_updated_at: string | null;
  status_label: string;
  status_board_label: string;
  driver_name: string | null;
  detailer_name: string | null;
  assignee: string | null;
  clean_overdue: boolean;
  service_overdue: boolean;
  service_due_soon: boolean;
  needs_attention: boolean;
  location_live: boolean;
  location_note: string | null;
}

export interface StatusHistory {
  car_id: string;
  from_status: string | null;
  to_status: string;
  trigger: string;
  source: string;
  at: string;
}

export interface Task {
  task_id: string;
  title: string;
  completed: boolean;
  completed_at: string | null;
}

export interface PhotoRequest {
  request_id: string;
  work_order_id: string;
  car_id: string;
  requested_by: "admin" | "simulated_random";
  prompt: string;
  status: "pending" | "uploaded";
  image_ref: string | null;
  sample_image?: string;
  requested_at: string;
  uploaded_at: string | null;
}

export interface WorkOrder {
  work_order_id: string;
  car_id: string;
  detailer_id: string;
  reason: string;
  status: "open" | "complete";
  tasks: Task[];
  opened_at: string;
  completed_at: string | null;
  tasks_completed: number;
  tasks_total: number;
  progress_label: string;
  pending_photo_count: number;
  uploaded_photo_count: number;
  photo_requests: PhotoRequest[];
  can_complete: boolean;
  plate: string | null;
  make: string | null;
  model: string | null;
  year: number | null;
  colour: string | null;
  detailer_name: string | null;
  detailer_shift: string | null;
}

export interface Detailer {
  detailer_id: string;
  display_name: string;
  shift: string;
  work_orders?: WorkOrder[];
  open_work_orders?: WorkOrder[];
}

export interface Driver {
  driver_id: string;
  display_name: string;
  active: boolean;
  assigned_car_id: string | null;
}

export interface InventoryStats {
  total: number;
  in_use: number;
  idle: number;
  detailing: number;
  currently_earning: number;
  idle_available: number;
  with_detailers: number;
  overdue_cleaning: string[];
  overdue_cleaning_count: number;
  overdue_service: string[];
  overdue_service_count: number;
  service_due_soon: string[];
  share_currently_earning_pct: number;
}

export interface FinancialRow {
  car_id: string;
  period: string;
  gross_trip_revenue: number;
  company_share: number;
  cleaning: number;
  servicing: number;
  idle_maintenance: number;
  insurance: number;
  other_operating: number;
  company_costs: number;
  margin: number;
  margin_pct: number | null;
  plate?: string;
  make?: string;
  model?: string;
  status?: CarStatus;
  status_label?: string;
  last_service_cost_hkd?: number;
  next_service_due?: string;
  last_serviced_at?: string;
  service_overdue?: boolean;
}

export interface MarginsSummary {
  period: string;
  company_share_note: string;
  total_company_revenue: number;
  total_costs: number;
  total_margin: number;
  loss_making_count: number;
  cars: FinancialRow[];
  in_use_comparison: FinancialRow[];
  idle_maintenance: Array<{
    car_id: string;
    plate: string;
    idle_maintenance: number;
    company_share: number;
    margin: number;
    status: string;
  }>;
  idle_maintenance_total: number;
  servicing: Array<{
    car_id: string;
    plate: string;
    servicing: number;
    last_service_cost_hkd: number;
    next_service_due: string;
    last_serviced_at: string;
    service_overdue: boolean;
  }>;
}

export interface InventoryFilters {
  make?: string;
  model?: string;
  year?: string;
  colour?: string;
  status?: string;
  detailer?: string;
  driver?: string;
  q?: string;
  clean_overdue?: string;
  service_overdue?: string;
  needs_attention?: string;
}

export interface UiAction {
  sort?: string | null;
  group_by?: string | null;
  filters?: InventoryFilters;
  flag_overdue?: boolean;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  pills?: Array<{ text: string; ok: boolean }>;
  photos?: PhotoRequest[];
  error?: boolean;
}
