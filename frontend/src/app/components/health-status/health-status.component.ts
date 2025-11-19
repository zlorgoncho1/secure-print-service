import { Component, OnInit, OnDestroy } from '@angular/core';
import { ApiService } from '../../services/api.service';
import { interval, Subscription } from 'rxjs';
import { startWith, switchMap } from 'rxjs/operators';

/**
 * Component for monitoring service health status
 */
@Component({
  selector: 'app-health-status',
  templateUrl: './health-status.component.html',
  styleUrls: ['./health-status.component.css']
})
export class HealthStatusComponent implements OnInit, OnDestroy {
  isHealthy = false;
  version = '';
  lastCheck = '';
  errorMessage = '';

  private healthCheckSubscription?: Subscription;
  private readonly CHECK_INTERVAL = 5000; // 5 seconds

  constructor(private apiService: ApiService) {}

  ngOnInit(): void {
    this.startHealthCheck();
  }

  ngOnDestroy(): void {
    this.stopHealthCheck();
  }

  /**
   * Start periodic health checks
   */
  private startHealthCheck(): void {
    this.healthCheckSubscription = interval(this.CHECK_INTERVAL)
      .pipe(
        startWith(0), // Check immediately on start
        switchMap(() => this.apiService.health())
      )
      .subscribe({
        next: (response) => {
          this.isHealthy = response.status === 'healthy';
          this.version = response.version;
          this.lastCheck = new Date().toLocaleTimeString('fr-FR');
          this.errorMessage = '';
        },
        error: (error) => {
          this.isHealthy = false;
          this.version = '';
          this.lastCheck = new Date().toLocaleTimeString('fr-FR');
          this.errorMessage = error.message;
        }
      });
  }

  /**
   * Stop periodic health checks
   */
  private stopHealthCheck(): void {
    if (this.healthCheckSubscription) {
      this.healthCheckSubscription.unsubscribe();
    }
  }

  /**
   * Manually trigger health check
   */
  checkNow(): void {
    this.apiService.health().subscribe({
      next: (response) => {
        this.isHealthy = response.status === 'healthy';
        this.version = response.version;
        this.lastCheck = new Date().toLocaleTimeString('fr-FR');
        this.errorMessage = '';
      },
      error: (error) => {
        this.isHealthy = false;
        this.version = '';
        this.lastCheck = new Date().toLocaleTimeString('fr-FR');
        this.errorMessage = error.message;
      }
    });
  }
}
