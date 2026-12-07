import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom, Observable } from 'rxjs';
import { environment } from '../environments/environment';

export interface BookImage {
  IDImagemLivro: number;
  Caminho: string;
  Ordem: number;
}

export interface Book {
  IDLivro: number;
  Nome: string;
  Descricao: string;
  Disponivel: boolean;
  Autor: {
    IDUsuario: number;
    Nome: string;
  };
  Imagens: BookImage[];
  CriadoEm: string;
  AtualizadoEm: string;
}

export interface BookSuggestion {
  IDLivro: number;
  Nome: string;
  Autor: string;
}

export interface BookListResponse {
  items: Book[];
  total: number;
  page: number;
  size: number;
}

export interface CatalogFilters {
  nome?: string;
  autor?: string;
  page?: number;
  size?: number;
}

const API_URL = `${environment.apiUrl}/api`;
const PAGE_SIZE = 100;

@Injectable({ providedIn: 'root' })
export class BookApi {
  private readonly http = inject(HttpClient);
  private readonly booksById = new Map<number, Book>();

  getCatalog(filters: CatalogFilters = {}): Observable<BookListResponse> {
    let params = new HttpParams();
    if (filters.nome) params = params.set('nome', filters.nome);
    if (filters.autor) params = params.set('autor', filters.autor);
    if (filters.page) params = params.set('page', filters.page);
    if (filters.size) params = params.set('size', filters.size);

    return this.http.get<BookListResponse>(`${API_URL}/books`, { params });
  }

  getSuggestions(query: string): Observable<BookSuggestion[]> {
    const params = new HttpParams().set('q', query).set('limit', 8);
    return this.http.get<BookSuggestion[]>(`${API_URL}/books/autocomplete`, { params });
  }

  rememberBooks(books: Book[]): void {
    for (const book of books) this.booksById.set(book.IDLivro, book);
  }

  async findBook(id: number): Promise<Book | null> {
    const cached = this.booksById.get(id);
    if (cached) return cached;

    const firstPage = await firstValueFrom(
      this.getCatalog({ page: 1, size: PAGE_SIZE }),
    );
    this.rememberBooks(firstPage.items);
    const match = firstPage.items.find((book) => book.IDLivro === id);
    if (match) return match;

    const pageCount = Math.ceil(firstPage.total / PAGE_SIZE);
    for (let page = 2; page <= pageCount; page += 1) {
      const result = await firstValueFrom(this.getCatalog({ page, size: PAGE_SIZE }));
      this.rememberBooks(result.items);
      const book = result.items.find((item) => item.IDLivro === id);
      if (book) return book;
    }

    return null;
  }

  imageUrl(path: string): string {
    return path.startsWith('http') ? path : `${environment.apiUrl}${path}`;
  }
}
