/**
 * Response model for /sync endpoint
 */
export interface SyncResponse {
  token: string;
  printer?: string;
  message?: string;
}
