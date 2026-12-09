import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../environments/environment';
import { AuthenticatedUser, UserRole } from './auth.service';

export interface UserCredentials {
  nome: string;
  email: string;
  login: string;
  senha: string;
}

export interface UserProfile {
  id_usuario: number;
  nome: string;
  email?: string;
  login?: string;
  perfil: UserRole;
  ativo?: boolean;
}

const API_URL = `${environment.apiUrl}/api`;

@Injectable({ providedIn: 'root' })
export class UserApi {
  private readonly http = inject(HttpClient);

  registerReader(user: UserCredentials): Observable<AuthenticatedUser> {
    return this.http.post<AuthenticatedUser>(`${API_URL}/auth/register`, user);
  }

  createWriter(user: UserCredentials): Observable<AuthenticatedUser> {
    return this.http.post<AuthenticatedUser>(`${API_URL}/backoffice/escritores`, user);
  }

  listUsers(role?: UserRole): Observable<AuthenticatedUser[]> {
    let params = new HttpParams();
    if (role) params = params.set('perfil', role);
    return this.http.get<AuthenticatedUser[]>(`${API_URL}/backoffice/usuarios`, { params });
  }

  getProfile(userId: number): Observable<UserProfile> {
    return this.http.get<UserProfile>(`${API_URL}/users/${userId}`);
  }

  promoteReader(userId: number): Observable<AuthenticatedUser> {
    return this.http.post<AuthenticatedUser>(
      `${API_URL}/backoffice/usuarios/${userId}/promover`,
      {},
    );
  }

  demoteWriter(userId: number): Observable<AuthenticatedUser> {
    return this.http.post<AuthenticatedUser>(
      `${API_URL}/backoffice/usuarios/${userId}/despromover`,
      {},
    );
  }

  changeUserSituation(userId: number, ativo: boolean): Observable<AuthenticatedUser> {
    return this.http.patch<AuthenticatedUser>(
      `${API_URL}/backoffice/usuarios/${userId}/situacao`,
      { ativo },
    );
  }

  resetUserPassword(userId: number, novaSenha: string): Observable<AuthenticatedUser> {
    return this.http.patch<AuthenticatedUser>(
      `${API_URL}/backoffice/usuarios/${userId}/senha`,
      { nova_senha: novaSenha },
    );
  }
}
