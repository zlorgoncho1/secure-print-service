import { Injectable } from '@angular/core';

/**
 * Service for managing authentication token in localStorage
 */
@Injectable({
  providedIn: 'root'
})
export class TokenService {
  private readonly TOKEN_KEY = 'secure_print_token';
  private readonly PRINTER_KEY = 'secure_print_printer';

  /**
   * Save token to localStorage
   * @param token - Authentication token (UUID format)
   */
  setToken(token: string): void {
    if (this.isValidToken(token)) {
      localStorage.setItem(this.TOKEN_KEY, token);
    } else {
      console.warn('Invalid token format');
    }
  }

  /**
   * Get current token from localStorage
   * @returns Token string or null
   */
  getToken(): string | null {
    return localStorage.getItem(this.TOKEN_KEY);
  }

  /**
   * Clear token from localStorage
   */
  clearToken(): void {
    localStorage.removeItem(this.TOKEN_KEY);
  }

  /**
   * Check if token exists
   * @returns True if token exists
   */
  hasToken(): boolean {
    return this.getToken() !== null;
  }

  /**
   * Get masked token for display (shows first 8 and last 4 characters)
   * Example: a1b2c3d4...7890
   * @returns Masked token string
   */
  getMaskedToken(): string {
    const token = this.getToken();
    if (!token) {
      return '';
    }
    if (token.length <= 12) {
      return token;
    }
    return `${token.substring(0, 8)}...${token.substring(token.length - 4)}`;
  }

  /**
   * Save printer name to localStorage
   * @param printer - Printer name
   */
  setPrinter(printer: string | undefined): void {
    if (printer) {
      localStorage.setItem(this.PRINTER_KEY, printer);
    } else {
      localStorage.removeItem(this.PRINTER_KEY);
    }
  }

  /**
   * Get saved printer name
   * @returns Printer name or null
   */
  getPrinter(): string | null {
    return localStorage.getItem(this.PRINTER_KEY);
  }

  /**
   * Clear printer from localStorage
   */
  clearPrinter(): void {
    localStorage.removeItem(this.PRINTER_KEY);
  }

  /**
   * Clear all data (token and printer)
   */
  clearAll(): void {
    this.clearToken();
    this.clearPrinter();
  }

  /**
   * Validate token format.
   *
   * Accepts either a standard UUID (frontend original format)
   * or a 64-character hex string (backend secure token).
   *
   * @param token - Token to validate
   * @returns True if token format is recognized
   */
  private isValidToken(token: string): boolean {
    const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
    const hex64Regex = /^[0-9a-f]{64}$/i;
    return uuidRegex.test(token) || hex64Regex.test(token);
  }
}
