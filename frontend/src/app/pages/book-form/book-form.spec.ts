import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { AuthService } from '../../auth.service';
import { Book, BookApi } from '../../book-api';
import { UserApi } from '../../user-api';
import { BookForm } from './book-form';

describe('BookForm', () => {
  let fixture: ComponentFixture<BookForm>;
  let api: {
    createBook: ReturnType<typeof vi.fn>;
    uploadImages: ReturnType<typeof vi.fn>;
    imageUrl: ReturnType<typeof vi.fn>;
  };

  const savedBook: Book = {
    id_livro: 5,
    nome: 'Livro de teste',
    descricao: 'Descrição do livro de teste.',
    disponivel: true,
    autor: { id_usuario: 8, nome: 'Escritor de teste' },
    imagens: [
      { id_imagem_livro: 1, caminho: '/media/1.jpg', ordem: 1 },
      { id_imagem_livro: 2, caminho: '/media/2.jpg', ordem: 2 },
      { id_imagem_livro: 3, caminho: '/media/3.jpg', ordem: 3 },
    ],
    criado_em: '2026-01-01T00:00:00Z',
    atualizado_em: '2026-01-01T00:00:00Z',
  };

  beforeEach(async () => {
    api = {
      createBook: vi.fn(() => of(savedBook)),
      uploadImages: vi.fn(() => of([])),
      imageUrl: vi.fn((path: string) => path),
    };
    await TestBed.configureTestingModule({
      imports: [BookForm],
      providers: [
        provideRouter([]),
        {
          provide: ActivatedRoute,
          useValue: { snapshot: { paramMap: convertToParamMap({}) } },
        },
        { provide: BookApi, useValue: api },
        { provide: UserApi, useValue: { listUsers: vi.fn(() => of([])) } },
        { provide: AuthService, useValue: { currentUser: signal({ perfil: 'ESCRITOR' }) } },
      ],
    }).compileComponents();
    fixture = TestBed.createComponent(BookForm);
    fixture.detectChanges();
  });

  it('requires at least three images before creating a book', () => {
    fixture.componentInstance.form.setValue({
      nome: 'Livro de teste',
      descricao: 'Descrição',
      disponivel: true,
      id_usuario: null,
    });

    fixture.componentInstance.submit();

    expect(fixture.componentInstance.errorMessage()).toContain('ao menos 3 imagens');
    expect(api.uploadImages).not.toHaveBeenCalled();
    expect(api.createBook).not.toHaveBeenCalled();
  });

  it('creates a book using the authenticated writer and ordered saved images', () => {
    fixture.componentInstance.form.setValue({
      nome: ' Livro de teste ',
      descricao: ' Descrição do livro ',
      disponivel: true,
      id_usuario: null,
    });
    fixture.componentInstance.images.set(
      savedBook.imagens.map((image) => ({
        key: `saved-${image.id_imagem_livro}`,
        caminho: image.caminho,
        previewUrl: image.caminho,
      })),
    );

    fixture.componentInstance.submit();

    expect(api.uploadImages).toHaveBeenCalledWith([]);
    expect(api.createBook).toHaveBeenCalledWith({
      nome: 'Livro de teste',
      descricao: 'Descrição do livro',
      disponivel: true,
      imagens: [
        { caminho: '/media/1.jpg', ordem: 1 },
        { caminho: '/media/2.jpg', ordem: 2 },
        { caminho: '/media/3.jpg', ordem: 3 },
      ],
    });
    expect(fixture.componentInstance.successMessage()).toContain('cadastrado');
  });
});
