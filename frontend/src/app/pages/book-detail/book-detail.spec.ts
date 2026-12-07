import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { AuthService } from '../../auth.service';
import { Book, BookApi } from '../../book-api';
import { FavoritesApi } from '../../favorites-api';
import { BookDetail } from './book-detail';

describe('BookDetail', () => {
  let fixture: ComponentFixture<BookDetail>;
  const book: Book = {
    id_livro: 42,
    nome: 'Dom Casmurro',
    descricao: 'Um romance de Machado de Assis.',
    disponivel: true,
    autor: { id_usuario: 2, nome: 'Machado de Assis' },
    imagens: [],
    criado_em: '2026-01-01T00:00:00Z',
    atualizado_em: '2026-01-01T00:00:00Z',
  };

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [BookDetail],
      providers: [
        provideRouter([]),
        {
          provide: ActivatedRoute,
          useValue: { paramMap: of(convertToParamMap({ id: '42' })) },
        },
        {
          provide: BookApi,
          useValue: {
            findBook: vi.fn().mockResolvedValue(book),
            imageUrl: vi.fn((path: string) => path),
          },
        },
        { provide: FavoritesApi, useValue: { add: vi.fn(() => of(void 0)) } },
        { provide: AuthService, useValue: { currentUser: signal(null) } },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(BookDetail);
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
  });

  it('loads and displays the requested book details', () => {
    expect(fixture.nativeElement.textContent).toContain('Dom Casmurro');
    expect(fixture.nativeElement.textContent).toContain('Machado de Assis');
    expect(fixture.nativeElement.textContent).toContain('Um romance de Machado de Assis.');
  });
});
