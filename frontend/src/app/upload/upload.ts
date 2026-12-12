import { Component, inject, signal } from '@angular/core';
import { ChatApi } from '../chat-api';

@Component({
  selector: 'app-upload',
  templateUrl: './upload.html',
  styleUrl: './upload.css',
})
export class Upload {
  private api = inject(ChatApi);
  status = signal('');

  onFileSelected(event: Event) {
    const file = (event.target as HTMLInputElement).files?.[0];
    if (!file) return;
    this.status.set('Uploading...');
    this.api.upload(file).subscribe({
      next: () => this.status.set(''),
      // next: (r) => this.status.set(`${r.file} indexed (${r.chunks} chunks)`),
      error: (e) => this.status.set(e.error?.error ?? 'Upload failed'),
    });
  }
}