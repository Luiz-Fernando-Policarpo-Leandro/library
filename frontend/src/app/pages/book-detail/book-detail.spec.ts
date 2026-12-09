import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal, WritableSignal } from '@angular/core';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { AuthenticatedUser, AuthService } from '../../auth.service';
import { Book, BookApi } from '../../book-api';
import { FavoritesApi } from '../../favorites-api';
import { BookDetail } from './book-detail';

describe('BookDetail', () => {
  let fixture: ComponentFixture<BookDetail>;
  let currentUser: WritableSignal<AuthenticatedUser | null>;
  const favorites = {
    add: vi.fn(() => of(void 0)),
    remove: vi.fn(() => of(void 0)),
  };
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
    currentUser = signal<AuthenticatedUser | null>(null);
    favorites.add.mockClear();
    favorites.remove.mockClear();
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
        { provide: FavoritesApi, useValue: favorites },
        { provide: AuthService, useValue: { currentUser } },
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

  it('lets an authenticated writer add a favorite from the detail page', () => {
    currentUser.set({
      id_usuario: 3,
      nome: 'Escritor',
      email: 'writer@example.com',
      login: 'writer',
      perfil: 'ESCRITOR',
      ativo: true,
    });
    fixture.detectChanges();

    const button = fixture.nativeElement.querySelector('.favorite-button') as HTMLButtonElement;
    expect(button).toBeTruthy();
    button.click();
    fixture.detectChanges();

    expect(favorites.add).toHaveBeenCalledWith(book.id_livro);
    expect(fixture.nativeElement.textContent).toContain('Remover dos favoritos');
  });

  it('shows an "Em breve" alert when acquiring an available book', () => {
    const alertSpy = vi.spyOn(window, 'alert').mockImplementation(() => undefined);
    const button = fixture.nativeElement.querySelector('.acquire-button') as HTMLButtonElement;

    expect(button.textContent).toContain('Adquirir livro');
    button.click();

    expect(alertSpy).toHaveBeenCalledWith('Em breve!');
  });

  it('does not expose favorite controls to BackOffice users', () => {
    currentUser.set({
      id_usuario: 1,
      nome: 'BackOffice',
      email: 'admin@example.com',
      login: 'admin',
      perfil: 'BACKOFFICE',
      ativo: true,
    });
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.favorite-button')).toBeNull();
  });
});
