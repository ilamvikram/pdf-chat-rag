import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { of, switchMap, tap } from 'rxjs';

export interface Source {
  source: string;
  page: number;
  text: string;
}

export interface Message {
  role: 'user' | 'bot';
  text: string;
  sources?: Source[];
}

export interface AskResponse {
  answer: string;
  sources: Source[];
}

@Injectable({ providedIn: 'root' })
export class ChatApi {
  private http = inject(HttpClient);
  private base = 'https://pdf-chat-rag-rts8.onrender.com/api';
  private lastFile?: File;

  upload(file: File) {
    const fd = new FormData();
    fd.append('file', file);
    return this.http
      .post<{ message: string; file: string; chunks: number }>(`${this.base}/upload/`, fd)
      .pipe(tap(() => (this.lastFile = file)));
  }

  ask(question: string) {
    const request = () => this.http.post<AskResponse>(`${this.base}/ask/`, { question });

    return request().pipe(
      switchMap((res) => {
        const forgotten = res.answer === 'Please upload a PDF first.';
        if (!forgotten || !this.lastFile) return of(res);
        // server restart aagi PDF poiduchu: thirumba upload panni kelu
        return this.upload(this.lastFile).pipe(switchMap(() => request()));
      }),
    );
  }
}