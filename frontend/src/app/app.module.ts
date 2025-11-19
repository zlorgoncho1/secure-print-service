import { NgModule } from '@angular/core';
import { BrowserModule } from '@angular/platform-browser';
import { HttpClientModule } from '@angular/common/http';
import { CommonModule } from '@angular/common';

import { AppComponent } from './app.component';
import { ConnectionStatusComponent } from './components/connection-status/connection-status.component';
import { PdfUploadComponent } from './components/pdf-upload/pdf-upload.component';
import { HealthStatusComponent } from './components/health-status/health-status.component';

import { ApiService } from './services/api.service';
import { TokenService } from './services/token.service';

/**
 * Main application module
 */
@NgModule({
  declarations: [
    AppComponent,
    ConnectionStatusComponent,
    PdfUploadComponent,
    HealthStatusComponent
  ],
  imports: [
    BrowserModule,
    CommonModule,
    HttpClientModule
  ],
  providers: [
    ApiService,
    TokenService
  ],
  bootstrap: [AppComponent]
})
export class AppModule { }
