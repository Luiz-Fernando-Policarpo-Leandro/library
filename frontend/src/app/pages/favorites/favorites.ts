import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { Book } from '../../book-api';
import { FavoritesApi } from '../../favorites-api';
import { BookCard } from '../../shared/book-card/book-card';

@Component({
  selector: 'app-favorites',
  standalone: true,
  imports: [BookCard, RouterLink],
  templateUrl: './favorites.html',
  styleUrl: './favorites.css',
})
export class Favorites implements OnInit {
  private readonly api = inject(FavoritesApi);
  private readonly destroyRef = inject(DestroyRef);

  readonly books = signal<Book[]>([]);
  readonly loading = signal(true);
  readonly hasError = signal(false);
  readonly removingId = signal<number | null>(null);
  readonly feedback = signal('');

  ngOnInit(): void {
    this.api
      .list()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (books) => {
          this.books.set(books);
          this.loading.set(false);
        },
        error: () => {
          this.hasError.set(true);
          this.loading.set(false);
        },
      });
  }

  remove(book: Book): void {
    if (this.removingId() !== null) return;
    this.removingId.set(book.id_livro);
    this.feedback.set('');
    this.api
      .remove(book.id_livro)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => {
          this.books.update((books) => books.filter((item) => item.id_livro !== book.id_livro));
          this.removingId.set(null);
          this.feedback.set('Livro removido dos favoritos.');
        },
        error: () => {
          this.removingId.set(null);
          this.feedback.set('Não foi possível remover este favorito.');
        },
      });
  }
}
