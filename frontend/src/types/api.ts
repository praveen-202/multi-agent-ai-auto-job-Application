export interface PaginationMeta {
  page: number;
  limit: number;
  total: number;
  has_next: boolean;
}

export interface ApiResponse<T = unknown> {
  status: 'success' | 'error' | 'pending';
  code: string;
  message: string;
  data: T;
  meta: {
    timestamp: string;
    request_id: string;
    pagination?: PaginationMeta;
  };
  errors?: Array<{
    field: string;
    message: string;
    code: string;
  }>;
}

export interface ApiError {
  message: string;
  code: string;
  status: number;
  errors?: Array<{
    field: string;
    message: string;
    code: string;
  }>;
}
