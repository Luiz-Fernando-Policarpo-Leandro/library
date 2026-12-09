import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal, WritableSignal } from '@angular/core';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { BehaviorSubject, of } from 'rxjs';
import { AuthenticatedUser, AuthService } from '../../auth.service';
import { Book, BookApi } from '../../book-api';
import { BookManagement } from './book-management';

describe('BookManagement profile list', () => {
  let fixture: ComponentFixture<BookManagement>;
  let currentUser: WritableSignal<AuthenticatedUser | null>;
  let getUserBooks: ReturnType<typeof vi.fn>;

  const book: Book = {
    id_livro: 5,
    nome: 'Livro do perfil',
    descricao: 'Descrição',
    disponivel: true,
    autor: { id_usuario: 8, nome: 'Escritor' },
    imagens: [],
    criado_em: '2026-01-01T00:00:00Z',
    atualizado_em: '2026-01-01T00:00:00Z',
  };

  beforeEach(async () => {
    currentUser = signal<AuthenticatedUser | null>(null);
    getUserBooks = vi.fn((_id: number) => of([book]));
    const routeParams = new BehaviorSubject(convertToParamMap({ id: '8' }));

    await TestBed.configureTestingModule({
      imports: [BookManagement],
      providers: [
        provideRouter([]),
        { provide: ActivatedRoute, useValue: { paramMap: routeParams.asObservable() } },
        { provide: AuthService, useValue: { currentUser } },
        {
          provide: BookApi,
          useValue: {
            getMyBooks: vi.fn(() => of([])),
            getUserBooks,
            updateBook: vi.fn(() => of(book)),
          },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(BookManagement);
  });

  it('lets visitors see the author’s available books without edit controls', () => {
    fixture.detectChanges();

    const page = fixture.nativeElement as HTMLElement;
    expect(getUserBooks).toHaveBeenCalledWith(8);
    expect(page.textContent).toContain('Livro do perfil');
    expect(page.querySelector('.book-actions')).toBeNull();
    expect(page.querySelector('.management-links .primary-link')).toBeNull();
    expect(page.querySelector('a[href="/perfil/8"]')).toBeTruthy();
  });

  it('lets only the profile owner manage their books', () => {
    currentUser.set({
      id_usuario: 8,
      nome: 'Escritor',
      email: 'writer@example.com',
      login: 'writer',
      perfil: 'ESCRITOR',
      ativo: true,
    });
    fixture.detectChanges();

    const page = fixture.nativeElement as HTMLElement;
    expect(page.querySelector('.book-actions')?.textContent).toContain('Editar');
    expect(page.querySelector('.book-actions')?.textContent).toContain('Despublicar');
    expect(page.querySelector('.management-links .primary-link')).toBeNull();
  });

  it('does not let another writer manage the profile’s books', () => {
    currentUser.set({
      id_usuario: 7,
      nome: 'Outro escritor',
      email: 'other@example.com',
      login: 'other',
      perfil: 'ESCRITOR',
      ativo: true,
    });
    fixture.detectChanges();

    const page = fixture.nativeElement as HTMLElement;
    expect(page.querySelector('.book-actions')).toBeNull();
    expect(page.querySelector('.management-links .primary-link')).toBeNull();
  });

  it('lets backoffice manage books on any author profile', () => {
    currentUser.set({
      id_usuario: 1,
      nome: 'Backoffice',
      email: 'admin@example.com',
      login: 'admin',
      perfil: 'BACKOFFICE',
      ativo: true,
    });
    fixture.detectChanges();

    const page = fixture.nativeElement as HTMLElement;
    expect(page.querySelector('.book-actions')?.textContent).toContain('Editar');
    expect(page.querySelector('.book-actions')?.textContent).toContain('Despublicar');
  });
});
