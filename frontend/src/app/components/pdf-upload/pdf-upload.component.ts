import { Component, OnInit, Input } from '@angular/core';
import { ApiService } from '../../services/api.service';
import { TokenService } from '../../services/token.service';

/**
 * Component for PDF file upload and printing with drag & drop support
 */
@Component({
  selector: 'app-pdf-upload',
  templateUrl: './pdf-upload.component.html',
  styleUrls: ['./pdf-upload.component.css']
})
export class PdfUploadComponent implements OnInit {
  @Input() isConnected = false;

  selectedFile: File | null = null;
  isDragging = false;
  isUploading = false;
  uploadProgress = 0;
  successMessage = '';
  errorMessage = '';

  readonly MAX_FILE_SIZE = 50 * 1024 * 1024; // 50 MB

  constructor(
    private apiService: ApiService,
    private tokenService: TokenService
  ) {}

  ngOnInit(): void {}

  /**
   * Handle file selection from input
   */
  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    if (input.files && input.files.length > 0) {
      this.handleFile(input.files[0]);
    }
  }

  /**
   * Handle drag over event
   */
  onDragOver(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = true;
  }

  /**
   * Handle drag leave event
   */
  onDragLeave(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = false;
  }

  /**
   * Handle file drop event
   */
  onDrop(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = false;

    if (event.dataTransfer?.files && event.dataTransfer.files.length > 0) {
      this.handleFile(event.dataTransfer.files[0]);
    }
  }

  /**
   * Process selected file
   */
  private handleFile(file: File): void {
    this.clearMessages();

    // Validate file type
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      this.errorMessage = 'Seuls les fichiers PDF sont acceptés';
      return;
    }

    // Validate file size
    if (file.size > this.MAX_FILE_SIZE) {
      this.errorMessage = `Le fichier est trop volumineux (max: ${this.formatFileSize(this.MAX_FILE_SIZE)})`;
      return;
    }

    this.selectedFile = file;
  }

  /**
   * Print the selected PDF file
   */
  printFile(): void {
    if (!this.selectedFile || !this.isConnected) {
      return;
    }

    const token = this.tokenService.getToken();
    if (!token) {
      this.errorMessage = 'Token manquant. Veuillez vous reconnecter.';
      return;
    }

    this.isUploading = true;
    this.clearMessages();

    this.apiService.print(token, this.selectedFile).subscribe({
      next: (response) => {
        this.successMessage = response.message || 'Fichier envoyé à l\'impression avec succès';
        this.isUploading = false;
        this.selectedFile = null;
        // Clear success message after 5 seconds
        setTimeout(() => this.clearMessages(), 5000);
      },
      error: (error) => {
        this.errorMessage = error.message;
        this.isUploading = false;

        // If token invalid, suggest reconnection
        if (error.message.includes('Token invalide')) {
          setTimeout(() => {
            if (confirm('Token invalide. Voulez-vous vous reconnecter ?')) {
              // Emit event or call reconnect method
            }
          }, 1000);
        }
      }
    });
  }

  /**
   * Remove selected file
   */
  removeFile(): void {
    this.selectedFile = null;
    this.clearMessages();
  }

  /**
   * Clear all messages
   */
  clearMessages(): void {
    this.successMessage = '';
    this.errorMessage = '';
  }

  /**
   * Format file size for display
   */
  formatFileSize(bytes: number): string {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
  }

  /**
   * Get file size of selected file
   */
  get fileSize(): string {
    return this.selectedFile ? this.formatFileSize(this.selectedFile.size) : '';
  }
}
