import { Component } from '@angular/core';

/**
 * Main application component
 */
@Component({
  selector: 'app-root',
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.css']
})
export class AppComponent {
  title = 'Secure Print Service - Client de Test';
  isConnected = false;

  /**
   * Handle connection status changes
   */
  onConnectionChanged(connected: boolean): void {
    this.isConnected = connected;
  }
}
