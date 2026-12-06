import { CommonModule } from '@angular/common';
import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { from } from 'rxjs';
import { Book, BookApi } from '../../book-api';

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
  private readonly destroyRef = inject(DestroyRef);

  readonly book = signal<Book | null>(null);
  readonly loading = signal(true);
  readonly hasError = signal(false);
  readonly activeImage = signal(0);

  ngOnInit(): void {
    this.route.paramMap.pipe(takeUntilDestroyed(this.destroyRef)).subscribe((params) => {
      const id = Number(params.get('id'));
      this.book.set(null);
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
