import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';
import { environment } from '../environments/environment';

export type UserRole = 'LEITOR' | 'ESCRITOR' | 'BACKOFFICE';

export interface AuthenticatedUser {
  nome: string;
  perfil: UserRole;
}

interface LoginResponse extends AuthenticatedUser {
  access_token: string;
  token_type: string;
}

interface LoginCredentials {
  login: string;
  senha: string;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private accessToken: string | null = null;
  private readonly userState = signal<AuthenticatedUser | null>(null);
  readonly currentUser = this.userState.asReadonly();

  login(credentials: LoginCredentials): Observable<LoginResponse> {
    return this.http.post<LoginResponse>(
      `${environment.apiUrl}/api/auth/login`,
      credentials,
    ).pipe(
      tap(({ access_token, nome, perfil }) => {
        this.accessToken = access_token;
        this.userState.set({ nome, perfil });
      }),
    );
  }

  getAccessToken(): string | null {
    return this.accessToken;
  }

  logout(): void {
    this.accessToken = null;
    this.userState.set(null);
  }
}
