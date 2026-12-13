import { Component, inject, signal } from '@angular/core';
import { ChatApi } from '../chat-api';

@Component({
  selector: 'app-upload',
  templateUrl: './upload.html',
  styleUrl: './upload.css',
})
export class Upload {
  private api = inject(ChatApi);

  fileName = signal('');
  uploading = signal(false);
  error = signal('');

  onFileSelected(event: Event) {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;

    this.fileName.set(file.name);
    this.error.set('');
    this.uploading.set(true);

    this.api.upload(file).subscribe({
      next: () => {
        this.uploading.set(false);
        input.value = ''; // same file-a marubadiyum select panna mudiyum
      },
      error: (e) => {
        this.uploading.set(false);
        this.fileName.set('');
        this.error.set(e.error?.error ?? 'Upload failed');
        input.value = '';
      },
    });
  }
}