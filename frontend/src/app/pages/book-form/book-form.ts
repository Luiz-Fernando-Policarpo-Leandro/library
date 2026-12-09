import { HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, OnDestroy, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import {
  FormControl,
  FormGroup,
  ReactiveFormsModule,
  Validators,
} from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { finalize, of, switchMap } from 'rxjs';
import { AuthService } from '../../auth.service';
import { Book, BookApi, BookImageInput } from '../../book-api';
import { UserApi } from '../../user-api';

type ImageDraft = {
  key: string;
  previewUrl: string;
  caminho?: string;
  file?: File;
};

const MAX_FILE_BYTES = 10 * 1024 * 1024;
const MAX_TOTAL_BYTES = 30 * 1024 * 1024;
const MAX_FILES_PER_UPLOAD = 10;
const SUPPORTED_IMAGE_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp']);

@Component({
  selector: 'app-book-form',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './book-form.html',
  styleUrl: './book-form.css',
})
export class BookForm implements OnInit, OnDestroy {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly api = inject(BookApi);
  private readonly users = inject(UserApi);
  private readonly auth = inject(AuthService);
  private readonly destroyRef = inject(DestroyRef);

  readonly form = new FormGroup({
    nome: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.maxLength(150)],
    }),
    descricao: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required],
    }),
    disponivel: new FormControl(true, { nonNullable: true }),
    id_usuario: new FormControl<number | null>(null),
  });
  readonly images = signal<ImageDraft[]>([]);
  readonly writers = signal<Pick<Book['autor'], 'id_usuario' | 'nome'>[]>([]);
  readonly originalBook = signal<Book | null>(null);
  readonly loading = signal(false);
  readonly submitting = signal(false);
  readonly errorMessage = signal('');
  readonly successMessage = signal('');
  readonly bookId = signal<number | null>(null);

  get isBackoffice(): boolean {
    return this.auth.currentUser()?.perfil === 'BACKOFFICE';
  }

  get editing(): boolean {
    return this.bookId() !== null;
  }

  ngOnInit(): void {
    const rawId = this.route.snapshot.paramMap.get('id');
    if (rawId !== null) {
      const id = Number(rawId);
      if (!Number.isInteger(id) || id < 1) {
        this.errorMessage.set('Identificador de livro inválido.');
        return;
      }
      this.loadBook(id);
    } else if (this.isBackoffice) {
      this.loadWriters();
    }
  }

  ngOnDestroy(): void {
    for (const image of this.images()) {
      if (image.file) URL.revokeObjectURL(image.previewUrl);
    }
  }

  selectImages(event: Event): void {
    const input = event.target as HTMLInputElement;
    const selected = Array.from(input.files ?? []);
    input.value = '';
    if (this.submitting()) return;
    if (!selected.length) return;

    const invalid = selected.find(
      (file) => !SUPPORTED_IMAGE_TYPES.has(file.type) || file.size > MAX_FILE_BYTES,
    );
    if (invalid) {
      this.errorMessage.set('Use imagens JPEG, PNG ou WebP de até 10 MiB cada.');
      return;
    }
    if (selected.length > MAX_FILES_PER_UPLOAD) {
      this.errorMessage.set(`Selecione no máximo ${MAX_FILES_PER_UPLOAD} imagens por envio.`);
      return;
    }
    const selectedSize = selected.reduce((total, file) => total + file.size, 0);
    if (selectedSize > MAX_TOTAL_BYTES) {
      this.errorMessage.set('O total dos arquivos selecionados não pode exceder 30 MiB.');
      return;
    }

    this.errorMessage.set('');
    const newImages = selected.map((file) => ({
      key: this.makeImageKey(),
      file,
      previewUrl: URL.createObjectURL(file),
    }));
    this.images.update((images) => [...images, ...newImages]);
  }

  removeImage(index: number): void {
    if (this.submitting()) return;
    this.images.update((images) => {
      const removed = images[index];
      if (removed?.file) URL.revokeObjectURL(removed.previewUrl);
      return images.filter((_, currentIndex) => currentIndex !== index);
    });
  }

  moveImage(index: number, direction: -1 | 1): void {
    if (this.submitting()) return;
    this.images.update((images) => {
      const destination = index + direction;
      if (destination < 0 || destination >= images.length) return images;
      const reordered = [...images];
      [reordered[index], reordered[destination]] = [reordered[destination], reordered[index]];
      return reordered;
    });
  }

  submit(): void {
    if (this.submitting()) return;
    this.errorMessage.set('');
    this.successMessage.set('');
    this.form.markAllAsTouched();
    if (this.form.invalid) return;
    if (this.images().length < 3) {
      this.errorMessage.set('Adicione ao menos 3 imagens ao livro.');
      return;
    }

    const newImages = this.images().filter(
      (image): image is ImageDraft & { file: File } => image.file !== undefined,
    );
    if (newImages.length > MAX_FILES_PER_UPLOAD) {
      this.errorMessage.set(`Envie no máximo ${MAX_FILES_PER_UPLOAD} novas imagens por vez.`);
      return;
    }
    if (newImages.reduce((total, image) => total + image.file.size, 0) > MAX_TOTAL_BYTES) {
      this.errorMessage.set('O total dos arquivos novos não pode exceder 30 MiB.');
      return;
    }
    const authorId = this.form.controls.id_usuario.value;
    if (!this.editing && this.isBackoffice && authorId === null) {
      this.errorMessage.set('Selecione um escritor responsável.');
      return;
    }

    const existingBookId = this.bookId();
    const wasEditing = existingBookId !== null;
    this.submitting.set(true);
    this.form.disable();
    this.api
      .uploadImages(newImages.map((image) => image.file))
      .pipe(
        switchMap((uploaded) => {
          const uploadedPaths = new Map<string, string>();
          newImages.forEach((image, index) => {
            const uploadedImage = uploaded[index];
            if (!uploadedImage) throw new Error('Uma imagem enviada não foi processada.');
            uploadedPaths.set(image.key, uploadedImage.caminho);
          });
          const bookImages: BookImageInput[] = this.images().map((image, index) => {
            const caminho = image.caminho ?? uploadedPaths.get(image.key);
            if (!caminho) throw new Error('Uma imagem enviada não foi processada.');
            return { caminho, ordem: index + 1 };
          });
          const value = this.form.getRawValue();
          const payload = {
            nome: value.nome.trim(),
            descricao: value.descricao.trim(),
            disponivel: value.disponivel,
            imagens: bookImages,
          };

          if (existingBookId !== null) {
            return this.api.updateBook(existingBookId, payload);
          }
          if (this.isBackoffice && authorId !== null) {
            return this.api.createBook({ ...payload, id_usuario: authorId });
          }
          if (this.isBackoffice) {
            throw new Error('Selecione um escritor responsável.');
          }
          return this.api.createBook(payload);
        }),
        takeUntilDestroyed(this.destroyRef),
        finalize(() => {
          this.form.enable();
          this.submitting.set(false);
        }),
      )
      .subscribe({
        next: (book) => {
          this.replaceImagesWithSaved(book);
          this.originalBook.set(book);
          this.bookId.set(book.id_livro);
          this.successMessage.set(
            wasEditing ? 'Livro atualizado com sucesso.' : 'Livro cadastrado com sucesso.',
          );
        },
        error: (error: unknown) => {
          this.errorMessage.set(
            error instanceof HttpErrorResponse && error.status === 403
              ? 'Você não tem permissão para alterar esta publicação.'
              : error instanceof HttpErrorResponse && error.status === 422
                ? 'Confira as imagens e os dados informados.'
                : error instanceof Error && error.message === 'Selecione um escritor responsável.'
                  ? error.message
                  : 'Não foi possível salvar o livro. Tente novamente.',
          );
        },
      });
  }

  backToList(): void {
    if (this.submitting()) return;
    const destination = this.isBackoffice ? '/backoffice/livros' : '/meus-livros';
    void this.router.navigateByUrl(destination);
  }

  imageFailed(event: Event): void {
    (event.target as HTMLImageElement).hidden = true;
  }

  private loadBook(id: number): void {
    this.loading.set(true);
    this.api
      .getBook(id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (book) => {
          this.bookId.set(book.id_livro);
          this.originalBook.set(book);
          this.form.patchValue({
            nome: book.nome,
            descricao: book.descricao,
            disponivel: book.disponivel,
          });
          this.images.set(
            book.imagens.map((image) => ({
              key: `saved-${image.id_imagem_livro}`,
              caminho: image.caminho,
              previewUrl: this.api.imageUrl(image.caminho),
            })),
          );
          this.loading.set(false);
        },
        error: (error: unknown) => {
          this.errorMessage.set(
            error instanceof HttpErrorResponse && error.status === 404
              ? 'Este livro não existe ou você não pode visualizá-lo.'
              : 'Não foi possível carregar os dados do livro.',
          );
          this.loading.set(false);
        },
      });
  }

  private loadWriters(): void {
    this.users
      .listUsers('ESCRITOR')
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (users) => {
          this.writers.set(
            users
              .filter((user) => user.ativo)
              .map(({ id_usuario, nome }) => ({ id_usuario, nome })),
          );
        },
        error: () => this.errorMessage.set('Não foi possível carregar os escritores.'),
      });
  }

  private replaceImagesWithSaved(book: Book): void {
    for (const image of this.images()) {
      if (image.file) URL.revokeObjectURL(image.previewUrl);
    }
    this.images.set(
      book.imagens.map((image) => ({
        key: `saved-${image.id_imagem_livro}`,
        caminho: image.caminho,
        previewUrl: this.api.imageUrl(image.caminho),
      })),
    );
  }

  private makeImageKey(): string {
    return `new-${Date.now()}-${Math.random().toString(36).slice(2)}`;
  }
}
