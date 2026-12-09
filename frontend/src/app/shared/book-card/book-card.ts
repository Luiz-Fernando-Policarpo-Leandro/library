import { CommonModule } from '@angular/common';
import { Component, input, output } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Book, BookApi } from '../../book-api';

export type BookCardMode = 'managed' | 'favorite' | 'readonly';

@Component({
  selector: 'app-book-card',
  standalone: true,
  imports: [CommonModule, RouterLink],
  templateUrl: './book-card.html',
  styleUrl: './book-card.css',
})
export class BookCard {
  readonly book = input.required<Book>();
  readonly mode = input<BookCardMode>('managed');
  readonly busy = input(false);
  readonly edit = output<Book>();
  readonly toggleAvailability = output<Book>();
  readonly removeFavorite = output<Book>();

  constructor(private readonly api: BookApi) {}

  imageUrl(path: string): string {
    return this.api.imageUrl(path);
  }

  imageFailed(event: Event): void {
    (event.target as HTMLImageElement).hidden = true;
  }
}
