import { CommonModule } from '@angular/common';
import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormControl, ReactiveFormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { catchError, debounceTime, distinctUntilChanged, of, switchMap } from 'rxjs';
import { AuthService } from '../../auth.service';
import { Book, BookApi, BookSuggestion } from '../../book-api';
import { FavoritesApi } from '../../favorites-api';

@Component({
  selector: 'app-catalog',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  templateUrl: './catalog.html',
  styleUrl: './catalog.css',
})
export class Catalog implements OnInit {
  private readonly api = inject(BookApi);
  private readonly favorites = inject(FavoritesApi);
  readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);

  readonly searchControl = new FormControl('', { nonNullable: true });
  readonly authorControl = new FormControl('', { nonNullable: true });
  readonly books = signal<Book[]>([]);
  readonly suggestions = signal<BookSuggestion[]>([]);
  readonly page = signal(1);
  readonly total = signal(0);
  readonly loading = signal(true);
  readonly loadingSuggestions = signal(false);
  readonly hasError = signal(false);
  readonly suggestionError = signal(false);
  readonly favoriteBusyId = signal<number | null>(null);
  readonly favoriteMessage = signal('');
  readonly pageSize = 12;

  canFavorite(): boolean {
    const role = this.auth.currentUser()?.perfil;
    return role === 'LEITOR' || role === 'ESCRITOR';
  }

  ngOnInit(): void {
    this.loadBooks();
    this.searchControl.valueChanges
      .pipe(
        debounceTime(250),
        distinctUntilChanged(),
        switchMap((value) => {
          const query = value.trim();
          this.suggestionError.set(false);
          this.loadingSuggestions.set(query.length > 0);
          if (!query) return of([]);
          return this.api.getSuggestions(query).pipe(
            catchError(() => {
              this.suggestionError.set(true);
              return of([]);
            }),
          );
        }),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe((items) => {
        this.suggestions.set(items);
        this.loadingSuggestions.set(false);
      });
  }

  get lastPage(): number {
    return Math.max(1, Math.ceil(this.total() / this.pageSize));
  }

  search(): void {
    this.suggestions.set([]);
    this.loadBooks(1);
  }

  selectSuggestion(id: number): void {
    this.suggestions.set([]);
    void this.router.navigate(['/livros', id]);
  }

  goToPage(page: number): void {
    if (page < 1 || page > this.lastPage || page === this.page()) return;
    this.loadBooks(page);
    document.getElementById('catalogo')?.scrollIntoView({ behavior: 'smooth' });
  }

  imageFailed(event: Event): void {
    (event.target as HTMLImageElement).hidden = true;
  }

  imageUrl(path: string): string {
    return this.api.imageUrl(path);
  }

  toggleFavorite(book: Book): void {
    if (!this.canFavorite() || this.favoriteBusyId() !== null) return;
    this.favoriteBusyId.set(book.id_livro);
    this.favoriteMessage.set('');
    const request = book.favorito
      ? this.favorites.remove(book.id_livro)
      : this.favorites.add(book.id_livro);
    request.pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: () => {
        const favorited = !book.favorito;
        this.books.update((books) =>
          books.map((item) =>
            item.id_livro === book.id_livro ? { ...item, favorito: favorited } : item,
          ),
        );
        this.favoriteMessage.set(
          favorited ? 'Livro adicionado aos favoritos.' : 'Livro removido dos favoritos.',
        );
        this.favoriteBusyId.set(null);
      },
      error: () => {
        this.favoriteMessage.set('Não foi possível atualizar este favorito.');
        this.favoriteBusyId.set(null);
      },
    });
  }

  private loadBooks(page = 1): void {
    this.loading.set(true);
    this.hasError.set(false);
    this.suggestions.set([]);
    this.api
      .getCatalog({
        nome: this.searchControl.value.trim() || undefined,
        autor: this.authorControl.value.trim() || undefined,
        page,
        size: this.pageSize,
      })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (result) => {
          this.books.set(result.items);
          this.total.set(result.total);
          this.page.set(result.page);
          this.loading.set(false);
        },
        error: () => {
          this.books.set([]);
          this.total.set(0);
          this.hasError.set(true);
          this.loading.set(false);
        },
      });
  }
}
