import {
  HttpErrorResponse,
  HttpInterceptorFn,
} from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';
import { environment } from '../environments/environment';
import { AuthService } from './auth.service';

const AUTH_ENDPOINTS = [
  '/api/auth/login',
  '/api/auth/me',
  '/api/auth/logout',
  '/api/auth/register',
  '/api/auth/password',
];

export const authInterceptor: HttpInterceptorFn = (request, next) => {
  const apiOrigin = new URL(environment.apiUrl).origin;
  const requestUrl = new URL(request.url, environment.apiUrl);
  if (requestUrl.origin !== apiOrigin) return next(request);

  const auth = inject(AuthService);
  const router = inject(Router);
  const credentialedRequest = request.clone({ withCredentials: true });

  return next(credentialedRequest).pipe(
    catchError((error: unknown) => {
      const isAuthEndpoint = AUTH_ENDPOINTS.some((path) =>
        requestUrl.pathname.endsWith(path),
      );
      if (
        error instanceof HttpErrorResponse &&
        error.status === 401 &&
        auth.initialized() &&
        !isAuthEndpoint
      ) {
        auth.clearSession();
        if (router.url !== '/login' && !router.url.startsWith('/login?')) {
          void router.navigate(['/login'], {
            queryParams: { returnUrl: router.url },
          });
        }
      }
      return throwError(() => error);
    }),
  );
};
