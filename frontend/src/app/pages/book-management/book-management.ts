import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { EMPTY, switchMap } from 'rxjs';
import { Book, BookApi } from '../../book-api';
import { AuthService } from '../../auth.service';
import { BookCard } from '../../shared/book-card/book-card';

@Component({
  selector: 'app-book-management',
  standalone: true,
  imports: [BookCard, RouterLink],
  templateUrl: './book-management.html',
  styleUrl: './book-management.css',
})
export class BookManagement implements OnInit {
  private readonly api = inject(BookApi);
  private readonly auth = inject(AuthService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);

  readonly books = signal<Book[]>([]);
  readonly profileUserId = signal<number | null>(null);
  readonly loading = signal(true);
  readonly hasError = signal(false);
  readonly busyBookId = signal<number | null>(null);
  readonly feedback = signal('');

  get isBackoffice(): boolean {
    return this.auth.currentUser()?.perfil === 'BACKOFFICE';
  }

  get isProfileBooks(): boolean {
    return this.profileUserId() !== null;
  }

  get canManageBooks(): boolean {
    const user = this.auth.currentUser();
    const profileUserId = this.profileUserId();
    return user?.perfil === 'BACKOFFICE'
      || (user?.perfil === 'ESCRITOR'
        && (profileUserId === null || user.id_usuario === profileUserId));
  }

  ngOnInit(): void {
    this.route.paramMap
      .pipe(
        switchMap((params) => {
          this.loading.set(true);
          this.hasError.set(false);
          this.books.set([]);
          const routeId = params.get('id');
          if (routeId === null) {
            this.profileUserId.set(null);
            return this.api.getMyBooks();
          }

          const userId = Number(routeId);
          this.profileUserId.set(userId);
          if (!Number.isInteger(userId) || userId < 1) {
            this.loading.set(false);
            this.hasError.set(true);
            return EMPTY;
          }
          return this.api.getUserBooks(userId);
        }),
        takeUntilDestroyed(this.destroyRef),
      )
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

  edit(book: Book): void {
    void this.router.navigate(['/livros', book.id_livro, 'editar']);
  }

  toggleAvailability(book: Book): void {
    if (this.busyBookId() !== null) return;
    this.busyBookId.set(book.id_livro);
    this.feedback.set('');
    this.api
      .updateBook(book.id_livro, { disponivel: !book.disponivel })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (updated) => {
          this.books.update((books) =>
            books.map((item) => item.id_livro === updated.id_livro ? updated : item),
          );
          this.feedback.set(
            updated.disponivel
              ? 'Publicação disponibilizada.'
              : 'Publicação desativada e removida dos favoritos.',
          );
          this.busyBookId.set(null);
        },
        error: () => {
          this.feedback.set('Não foi possível alterar a disponibilidade.');
          this.busyBookId.set(null);
        },
      });
  }

}
