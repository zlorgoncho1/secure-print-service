import { Component, OnInit, Output, EventEmitter } from '@angular/core';
import { ApiService } from '../../services/api.service';
import { TokenService } from '../../services/token.service';

/**
 * Component for managing connection status and token
 */
@Component({
  selector: 'app-connection-status',
  templateUrl: './connection-status.component.html',
  styleUrls: ['./connection-status.component.css']
})
export class ConnectionStatusComponent implements OnInit {
  isConnected = false;
  isLoading = false;
  errorMessage = '';
  printerName = '';

  @Output() connectionChanged = new EventEmitter<boolean>();

  constructor(
    private apiService: ApiService,
    private tokenService: TokenService
  ) {}

  ngOnInit(): void {
    // Check if token exists on init
    this.checkConnection();
  }

  /**
   * Check if user is already connected
   */
  private checkConnection(): void {
    this.isConnected = this.tokenService.hasToken();
    this.printerName = this.tokenService.getPrinter() || 'Aucune imprimante configurée';
  }

  /**
   * Get masked token for display
   */
  get maskedToken(): string {
    return this.tokenService.getMaskedToken();
  }

  /**
   * Connect to service and get token
   */
  connect(): void {
    this.isLoading = true;
    this.errorMessage = '';

    this.apiService.sync().subscribe({
      next: (response) => {
        this.tokenService.setToken(response.token);
        this.tokenService.setPrinter(response.printer);
        this.isConnected = true;
        this.printerName = response.printer || 'Aucune imprimante configurée';
        this.isLoading = false;
        this.connectionChanged.emit(true);
      },
      error: (error) => {
        this.errorMessage = error.message;
        this.isLoading = false;
        this.isConnected = false;
        this.connectionChanged.emit(false);
      }
    });
  }

  /**
   * Disconnect and invalidate token
   */
  disconnect(): void {
    const token = this.tokenService.getToken();
    if (!token) {
      this.handleDisconnectSuccess();
      return;
    }

    this.isLoading = true;
    this.errorMessage = '';

    this.apiService.disconnect(token).subscribe({
      next: () => {
        this.handleDisconnectSuccess();
      },
      error: (error) => {
        // Even if disconnect fails, clear local token
        this.handleDisconnectSuccess();
        console.error('Disconnect error:', error.message);
      }
    });
  }

  /**
   * Handle successful disconnection
   */
  private handleDisconnectSuccess(): void {
    this.tokenService.clearAll();
    this.isConnected = false;
    this.printerName = '';
    this.isLoading = false;
    this.connectionChanged.emit(false);
  }

  /**
   * Clear error message
   */
  clearError(): void {
    this.errorMessage = '';
  }
}
