import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';

interface Usage { used: number; limit: number; remaining: number; groq_used: number; provider: 'gemini' | 'groq'; }

@Component({
  selector: 'app-usage-bar',
  imports: [],
  templateUrl: './usage-bar.html',
  styleUrl: './usage-bar.css',
})
export class UsageBar implements OnInit {
  private http = inject(HttpClient);
  usage = signal<Usage | null>(null);

  ngOnInit() {
    this.load();
  }

  load() {
    this.http.get<Usage>('https://pdf-chat-rag-rts8.onrender.com/api/usage/')
      .subscribe(u => this.usage.set(u));
  }
}