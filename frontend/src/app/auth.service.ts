import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { firstValueFrom, Observable, tap } from 'rxjs';
import { environment } from '../environments/environment';

export type UserRole = 'LEITOR' | 'ESCRITOR' | 'BACKOFFICE';

export interface AuthenticatedUser {
  id_usuario: number;
  nome: string;
  email: string;
  login: string;
  perfil: UserRole;
  ativo: boolean;
}

interface LoginCredentials {
  login: string;
  senha: string;
}

const AUTH_API = `${environment.apiUrl}/api/auth`;

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly userState = signal<AuthenticatedUser | null>(null);
  private readonly initializedState = signal(false);
  private readonly initializationErrorState = signal(false);
  private initialization: Promise<void> | null = null;
  readonly currentUser = this.userState.asReadonly();
  readonly initialized = this.initializedState.asReadonly();
  readonly initializationError = this.initializationErrorState.asReadonly();

  initialize(): Promise<void> {
    if (!this.initialization) {
      this.initialization = firstValueFrom(
        this.http.get<AuthenticatedUser>(`${AUTH_API}/me`),
      )
        .then((user) => {
          this.userState.set(user);
        })
        .catch((error: unknown) => {
          this.userState.set(null);
          this.initializationErrorState.set(
            !(error instanceof HttpErrorResponse && error.status === 401),
          );
        })
        .finally(() => this.initializedState.set(true));
    }

    return this.initialization;
  }

  login(credentials: LoginCredentials): Observable<AuthenticatedUser> {
    return this.http
      .post<AuthenticatedUser>(`${AUTH_API}/login`, credentials)
      .pipe(
        tap((user) => {
          this.userState.set(user);
          this.initializedState.set(true);
          this.initializationErrorState.set(false);
        }),
      );
  }

  logout(): Observable<void> {
    return this.http
      .post<void>(`${AUTH_API}/logout`, {})
      .pipe(tap(() => this.clearSession()));
  }

  changePassword(currentPassword: string, newPassword: string): Observable<void> {
    return this.http
      .patch<void>(`${AUTH_API}/password`, {
        senha_atual: currentPassword,
        nova_senha: newPassword,
      })
      .pipe(tap(() => this.clearSession()));
  }

  clearSession(): void {
    this.userState.set(null);
  }
}
