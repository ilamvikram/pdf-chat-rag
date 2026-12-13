import { Component } from '@angular/core';
import { Upload } from './upload/upload';
import { Chat } from './chat/chat';
import { UsageBar } from './usage-bar/usage-bar';

@Component({
  selector: 'app-root',
  imports: [Upload, Chat],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {}