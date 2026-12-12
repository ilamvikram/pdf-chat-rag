import { Component, inject, output, signal } from '@angular/core'; 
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
asked = output<void>();
  messages = signal<Message[]>([]);
  loading = signal(false);
  question = '';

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
        this.messages.update((m) => [...m, { role: 'bot', text: 'Something went wrong. Is the backend running?' }]);
        this.loading.set(false);
        this.asked.emit();
      },
    });
  }
}