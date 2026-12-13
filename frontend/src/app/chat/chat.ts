import { Component, ElementRef, effect, inject, output, signal, viewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ChatApi, Message } from '../chat-api';
import { MessageBubble } from '../message-bubble/message-bubble';

@Component({
  selector: 'app-chat',
  imports: [FormsModule, MessageBubble],
  templateUrl: './chat.html',
  styleUrl: './chat.css',
})
export class Chat {
  private api = inject(ChatApi);
  private scroller = viewChild<ElementRef<HTMLDivElement>>('scroller');

  asked = output<void>();
  messages = signal<Message[]>([]);
  loading = signal(false);
  question = '';

  constructor() {
    // Pudhu message / "Thinking..." vandha keezha scroll pannum
    effect(() => {
      this.messages();
      this.loading();
      setTimeout(() => {
        const el = this.scroller()?.nativeElement;
        if (el) el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
      });
    });
  }

  send() {
    const q = this.question.trim();
    if (!q) return;
    this.messages.update((m) => [...m, { role: 'user', text: q }]);
    this.question = '';
    this.loading.set(true);
    this.api.ask(q).subscribe({
      next: (res) => {
        this.messages.update((m) => [...m, { role: 'bot', text: res.answer, sources: res.sources }]);
        this.loading.set(false);
        this.asked.emit();
      },
      error: () => {
        this.messages.update((m) => [...m, { role: 'bot', text: 'Something went wrong, try again.' }]);
        this.loading.set(false);
        this.asked.emit();
      },
    });
  }
}