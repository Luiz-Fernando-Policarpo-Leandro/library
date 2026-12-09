import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom, Observable, of } from 'rxjs';
import { environment } from '../environments/environment';

export interface BookImage {
  id_imagem_livro: number;
  caminho: string;
  ordem: number;
}

export interface Book {
  id_livro: number;
  nome: string;
  descricao: string;
  disponivel: boolean;
  favorito?: boolean;
  autor: {
    id_usuario: number;
    nome: string;
  };
  imagens: BookImage[];
  criado_em: string;
  atualizado_em: string;
}

export interface BookImageInput {
  caminho: string;
  ordem: number;
}

export interface BookCreateRequest {
  nome: string;
  descricao: string;
  disponivel: boolean;
  imagens: BookImageInput[];
  id_usuario?: number;
}

export interface BookUpdateRequest {
  nome?: string;
  descricao?: string;
  disponivel?: boolean;
  imagens?: BookImageInput[];
}

export interface BookSuggestion {
  id_livro: number;
  nome: string;
  autor: string;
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

@Injectable({ providedIn: 'root' })
export class BookApi {
  private readonly http = inject(HttpClient);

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

  getBook(id: number): Observable<Book> {
    return this.http.get<Book>(`${API_URL}/books/${id}`);
  }

  async findBook(id: number): Promise<Book | null> {
    try {
      return await firstValueFrom(this.getBook(id));
    } catch (error) {
      if (error instanceof HttpErrorResponse && error.status === 404) return null;
      throw error;
    }
  }

  getMyBooks(): Observable<Book[]> {
    return this.http.get<Book[]>(`${API_URL}/books/mine`);
  }

  getUserBooks(userId: number): Observable<Book[]> {
    return this.http.get<Book[]>(`${API_URL}/users/${userId}/books`);
  }

  createBook(book: BookCreateRequest): Observable<Book> {
    return this.http.post<Book>(`${API_URL}/books`, book);
  }

  updateBook(id: number, book: BookUpdateRequest): Observable<Book> {
    return this.http.patch<Book>(`${API_URL}/books/${id}`, book);
  }

  uploadImages(files: readonly File[]): Observable<BookImageInput[]> {
    if (files.length === 0) return of([]);
    const formData = new FormData();
    for (const file of files) formData.append('files', file);
    return this.http.post<BookImageInput[]>(`${API_URL}/books/images`, formData);
  }

  imageUrl(path: string): string {
    return path.startsWith('http') ? path : `${environment.apiUrl}${path}`;
  }
}
