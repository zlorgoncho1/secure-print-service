/**
 * Response model for /health endpoint
 */
export interface HealthResponse {
  status: string;
  version: string;
  timestamp?: string;
}
