import { Injectable } from '@angular/core';
import { HttpClient, HttpErrorResponse, HttpHeaders } from '@angular/common/http';
import { Observable, throwError } from 'rxjs';
import { catchError } from 'rxjs/operators';
import { environment } from '../../environments/environment';
import {
  SyncResponse,
  PrintResponse,
  HealthResponse,
  DisconnectResponse
} from '../models';

/**
 * Service for all HTTP API calls to Secure Print Service
 */
@Injectable({
  providedIn: 'root'
})
export class ApiService {
  private apiUrl = environment.apiUrl;

  constructor(private http: HttpClient) {}

  /**
   * Connect to the service and get a token
   */
  sync(): Observable<SyncResponse> {
    return this.http.post<SyncResponse>(`${this.apiUrl}/sync`, {})
      .pipe(catchError(this.handleError));
  }

  /**
   * Print a PDF file
   * @param token - Authentication token
   * @param pdfFile - PDF file to print
   */
  print(token: string, pdfFile: File): Observable<PrintResponse> {
    const formData = new FormData();
    formData.append('token', token);
    // Backend expects field name 'pdf' for the uploaded file
    formData.append('pdf', pdfFile, pdfFile.name);

    return this.http.post<PrintResponse>(`${this.apiUrl}/print`, formData)
      .pipe(catchError(this.handleError));
  }

  /**
   * Disconnect and invalidate token
   * @param token - Authentication token
   */
  disconnect(token: string): Observable<DisconnectResponse> {
    // Backend expects JSON body: { "token": "..." }
    return this.http.post<DisconnectResponse>(`${this.apiUrl}/disconnect`, { token })
      .pipe(catchError(this.handleError));
  }

  /**
   * Check service health status
   */
  health(): Observable<HealthResponse> {
    return this.http.get<HealthResponse>(`${this.apiUrl}/health`)
      .pipe(catchError(this.handleError));
  }

  /**
   * Handle HTTP errors
   * @param error - HTTP error response
   */
  private handleError(error: HttpErrorResponse): Observable<never> {
    let errorMessage = 'Une erreur est survenue';

    if (error.error instanceof ErrorEvent) {
      // Client-side or network error
      errorMessage = `Erreur réseau: ${error.error.message}`;
    } else {
      // Backend error
      switch (error.status) {
        case 0:
          errorMessage = 'Service non démarré. Assurez-vous que le service Secure Print est en cours d\'exécution.';
          break;
        case 400:
          errorMessage = error.error?.detail || 'Requête invalide';
          break;
        case 401:
          errorMessage = 'Token invalide ou expiré. Veuillez vous reconnecter.';
          break;
        case 413:
          errorMessage = 'Fichier trop volumineux. Taille maximale : 50 MB.';
          break;
        case 500:
          errorMessage = 'Erreur serveur. Veuillez réessayer.';
          break;
        default:
          errorMessage = `Erreur ${error.status}: ${error.error?.detail || error.message}`;
      }
    }

    return throwError(() => new Error(errorMessage));
  }
}
