import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';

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

  upload(file: File) {
    const fd = new FormData();
    fd.append('file', file);
    return this.http.post<{ message: string; file: string; chunks: number }>(`${this.base}/upload/`, fd);
  }

  ask(question: string) {
    return this.http.post<AskResponse>(`${this.base}/ask/`, { question });
  }
}