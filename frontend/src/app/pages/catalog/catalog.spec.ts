import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal, WritableSignal } from '@angular/core';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { AuthenticatedUser, AuthService } from '../../auth.service';
import { Book, BookApi, BookListResponse } from '../../book-api';
import { FavoritesApi } from '../../favorites-api';
import { Catalog } from './catalog';

describe('Catalog', () => {
  let fixture: ComponentFixture<Catalog>;
  let currentUser: WritableSignal<AuthenticatedUser | null>;
  const favorites = {
    add: vi.fn(() => of(void 0)),
    remove: vi.fn(() => of(void 0)),
  };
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
    currentUser = signal<AuthenticatedUser | null>(null);
    favorites.add.mockClear();
    favorites.remove.mockClear();
    await TestBed.configureTestingModule({
      imports: [Catalog],
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: { currentUser } },
        { provide: FavoritesApi, useValue: favorites },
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

  it('lets an authenticated writer toggle a book favorite with a heart control', () => {
    currentUser.set({
      id_usuario: 3,
      nome: 'Escritor',
      email: 'writer@example.com',
      login: 'writer',
      perfil: 'ESCRITOR',
      ativo: true,
    });
    fixture.detectChanges();

    const button = fixture.nativeElement.querySelector('.favorite-toggle') as HTMLButtonElement;
    expect(button.getAttribute('aria-label')).toBe('Adicionar Dom Casmurro aos favoritos');
    button.click();
    fixture.detectChanges();

    expect(favorites.add).toHaveBeenCalledWith(book.id_livro);
    expect(fixture.nativeElement.querySelector('.favorite-toggle')?.textContent).toContain('♥');
    expect(fixture.nativeElement.textContent).toContain('Livro adicionado aos favoritos.');
  });

  it('does not show favorite controls to BackOffice users', () => {
    currentUser.set({
      id_usuario: 1,
      nome: 'BackOffice',
      email: 'admin@example.com',
      login: 'admin',
      perfil: 'BACKOFFICE',
      ativo: true,
    });
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.favorite-toggle')).toBeNull();
  });
});
