import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../environments/environment';
import { Book } from './book-api';

const API_URL = `${environment.apiUrl}/api/favorites`;

@Injectable({ providedIn: 'root' })
export class FavoritesApi {
  private readonly http = inject(HttpClient);

  list(): Observable<Book[]> {
    return this.http.get<Book[]>(API_URL);
  }

  add(bookId: number): Observable<void> {
    return this.http.put<void>(`${API_URL}/${bookId}`, {});
  }

  remove(bookId: number): Observable<void> {
    return this.http.delete<void>(`${API_URL}/${bookId}`);
  }
}
