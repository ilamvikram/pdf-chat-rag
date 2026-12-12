import { Component, computed, input } from '@angular/core';
import { marked } from 'marked';
import { Message } from '../chat-api';

@Component({
  selector: 'app-message-bubble',
  templateUrl: './message-bubble.html',
  styleUrl: './message-bubble.css',
})
export class MessageBubble {
  msg = input.required<Message>();

  html = computed(() => marked.parse(this.msg().text, { async: false, breaks: true }) as string);
}