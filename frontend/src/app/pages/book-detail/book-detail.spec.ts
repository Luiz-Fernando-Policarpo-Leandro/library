import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { Book, BookApi } from '../../book-api';
import { BookDetail } from './book-detail';

describe('BookDetail', () => {
  let fixture: ComponentFixture<BookDetail>;
  const book: Book = {
    IDLivro: 42,
    Nome: 'Dom Casmurro',
    Descricao: 'Um romance de Machado de Assis.',
    Disponivel: true,
    Autor: { IDUsuario: 2, Nome: 'Machado de Assis' },
    Imagens: [],
    CriadoEm: '2026-01-01T00:00:00Z',
    AtualizadoEm: '2026-01-01T00:00:00Z',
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
