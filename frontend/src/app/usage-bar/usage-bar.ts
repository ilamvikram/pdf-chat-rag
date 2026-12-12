import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';

interface Usage { used: number; limit: number; remaining: number; }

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
    this.http.get<Usage>('http://127.0.0.1:8000/api/usage/')
      .subscribe(u => this.usage.set(u));
  }
}