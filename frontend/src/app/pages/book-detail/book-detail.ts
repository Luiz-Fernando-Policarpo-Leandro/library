import { CommonModule } from '@angular/common';
import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { from } from 'rxjs';
import { AuthService } from '../../auth.service';
import { Book, BookApi } from '../../book-api';
import { FavoritesApi } from '../../favorites-api';

@Component({
  selector: 'app-book-detail',
  standalone: true,
  imports: [CommonModule, RouterLink],
  templateUrl: './book-detail.html',
  styleUrl: './book-detail.css',
})
export class BookDetail implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly api = inject(BookApi);
  private readonly favorites = inject(FavoritesApi);
  private readonly destroyRef = inject(DestroyRef);

  readonly book = signal<Book | null>(null);
  readonly loading = signal(true);
  readonly hasError = signal(false);
  readonly activeImage = signal(0);
  readonly addingFavorite = signal(false);
  readonly favorited = signal(false);
  readonly favoriteMessage = signal('');
  readonly auth = inject(AuthService);

  canManage(book: Book): boolean {
    const user = this.auth.currentUser();
    return user?.perfil === 'BACKOFFICE'
      || (user?.perfil === 'ESCRITOR' && user.id_usuario === book.autor.id_usuario);
  }

  canFavorite(): boolean {
    const role = this.auth.currentUser()?.perfil;
    return role === 'LEITOR' || role === 'ESCRITOR';
  }

  showComingSoon(): void {
    window.alert('Em breve!');
  }

  toggleFavorite(book: Book): void {
    if (this.addingFavorite() || !this.canFavorite()) return;
    this.addingFavorite.set(true);
    this.favoriteMessage.set('');
    const request = this.favorited()
      ? this.favorites.remove(book.id_livro)
      : this.favorites.add(book.id_livro);
    request
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => {
          const favorited = !this.favorited();
          this.favorited.set(favorited);
          this.favoriteMessage.set(
            favorited ? 'Livro adicionado aos favoritos.' : 'Livro removido dos favoritos.',
          );
          this.addingFavorite.set(false);
        },
        error: () => {
          this.favoriteMessage.set('Não foi possível atualizar este favorito.');
          this.addingFavorite.set(false);
        },
      });
  }

  ngOnInit(): void {
    this.route.paramMap.pipe(takeUntilDestroyed(this.destroyRef)).subscribe((params) => {
      const id = Number(params.get('id'));
      this.book.set(null);
      this.favorited.set(false);
      this.loading.set(true);
      this.hasError.set(false);

      if (!Number.isInteger(id) || id < 1) {
        this.loading.set(false);
        return;
      }

      from(this.api.findBook(id))
        .pipe(takeUntilDestroyed(this.destroyRef))
        .subscribe({
          next: (book) => {
            this.book.set(book);
            this.favorited.set(book?.favorito === true);
            this.activeImage.set(0);
            this.loading.set(false);
          },
          error: () => {
            this.hasError.set(true);
            this.loading.set(false);
          },
        });
    });
  }

  imageUrl(path: string): string {
    return this.api.imageUrl(path);
  }

  chooseImage(index: number): void {
    this.activeImage.set(index);
  }

  imageFailed(event: Event): void {
    (event.target as HTMLImageElement).hidden = true;
  }
}
