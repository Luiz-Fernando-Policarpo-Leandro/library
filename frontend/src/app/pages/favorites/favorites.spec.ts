import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { BookApi } from '../../book-api';
import { FavoritesApi } from '../../favorites-api';
import { Favorites } from './favorites';

describe('Favorites', () => {
  let fixture: ComponentFixture<Favorites>;
  const book = {
    id_livro: 7,
    nome: 'Livro favorito',
    descricao: 'Descrição',
    disponivel: true,
    autor: { id_usuario: 3, nome: 'Escritor' },
    imagens: [],
    criado_em: '2026-01-01T00:00:00Z',
    atualizado_em: '2026-01-01T00:00:00Z',
  };
  const favorites = {
    list: vi.fn(() => of([book])),
    remove: vi.fn(() => of(void 0)),
  };

  beforeEach(async () => {
    favorites.list.mockClear();
    favorites.remove.mockClear();
    await TestBed.configureTestingModule({
      imports: [Favorites],
      providers: [
        provideRouter([]),
        { provide: FavoritesApi, useValue: favorites },
        { provide: BookApi, useValue: { imageUrl: (path: string) => path } },
      ],
    }).compileComponents();
    fixture = TestBed.createComponent(Favorites);
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
  });

  it('loads the authenticated user favorites and removes the selected book', () => {
    expect(favorites.list).toHaveBeenCalledOnce();
    expect(fixture.nativeElement.textContent).toContain('Livro favorito');

    fixture.componentInstance.remove(book);

    expect(favorites.remove).toHaveBeenCalledWith(book.id_livro);
    expect(fixture.componentInstance.books()).toEqual([]);
    expect(fixture.componentInstance.feedback()).toContain('removido dos favoritos');
  });
});
