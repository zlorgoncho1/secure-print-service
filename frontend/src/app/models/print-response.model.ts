/**
 * Response model for /print endpoint
 */
export interface PrintResponse {
  success: boolean;
  message: string;
  printer?: string;
  filename?: string;
}
