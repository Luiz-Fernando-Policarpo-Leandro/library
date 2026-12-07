import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { Book, BookApi, BookListResponse } from '../../book-api';
import { Catalog } from './catalog';

describe('Catalog', () => {
  let fixture: ComponentFixture<Catalog>;
  const book: Book = {
    id_livro: 1,
    nome: 'Dom Casmurro',
    descricao: 'Um romance.',
    disponivel: true,
    autor: { id_usuario: 2, nome: 'Machado de Assis' },
    imagens: [],
    criado_em: '2026-01-01T00:00:00Z',
    atualizado_em: '2026-01-01T00:00:00Z',
  };
  const response: BookListResponse = { items: [book], total: 1, page: 1, size: 12 };

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [Catalog],
      providers: [
        provideRouter([]),
        {
          provide: BookApi,
          useValue: {
            getCatalog: vi.fn(() => of(response)),
            getSuggestions: vi.fn(() => of([])),
            imageUrl: vi.fn((path: string) => path),
          },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(Catalog);
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
  });

  it('displays books returned by the catalog API', () => {
    expect(fixture.nativeElement.textContent).toContain('Dom Casmurro');
    expect(fixture.nativeElement.textContent).toContain('Machado de Assis');
    expect(fixture.nativeElement.textContent).toContain('1 livro');
  });
});
