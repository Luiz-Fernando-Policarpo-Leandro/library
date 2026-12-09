import { signal, WritableSignal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import {
  ActivatedRouteSnapshot,
  provideRouter,
  Router,
  RouterStateSnapshot,
  UrlTree,
} from '@angular/router';
import { AuthService, AuthenticatedUser } from './auth.service';
import { authGuard, guestGuard, roleGuard } from './auth.guard';
import { routes } from './app.routes';

const signedInUser: AuthenticatedUser = {
  id_usuario: 1,
  nome: 'Backoffice',
  email: 'admin@example.com',
  login: 'admin',
  perfil: 'BACKOFFICE',
  ativo: true,
};

describe('authentication guards', () => {
  let currentUser: WritableSignal<AuthenticatedUser | null>;
  const initialize = vi.fn().mockResolvedValue(undefined);

  beforeEach(() => {
    currentUser = signal<AuthenticatedUser | null>(null);
    initialize.mockClear();
    TestBed.configureTestingModule({
      providers: [
        { provide: AuthService, useValue: { currentUser, initialize } },
        provideRouter([]),
      ],
    });
  });

  it('waits for session initialization and redirects anonymous users to login', async () => {
    const result = await TestBed.runInInjectionContext(() =>
      authGuard(
        {} as ActivatedRouteSnapshot,
        { url: '/perfil' } as RouterStateSnapshot,
      ),
    );

    expect(initialize).toHaveBeenCalledOnce();
    expect(TestBed.inject(Router).serializeUrl(result as UrlTree))
      .toBe('/login?returnUrl=%2Fperfil');
  });

  it('redirects authenticated users away from login', async () => {
    currentUser.set(signedInUser);

    const result = await TestBed.runInInjectionContext(() => guestGuard(
      {} as ActivatedRouteSnapshot,
      {} as RouterStateSnapshot,
    ));

    expect(TestBed.inject(Router).serializeUrl(result as UrlTree))
      .toBe('/');
  });

  it('allows only users with a configured role', async () => {
    currentUser.set(signedInUser);
    const route = {
      data: { roles: ['BACKOFFICE'] },
    } as unknown as ActivatedRouteSnapshot;
    const authorized = await TestBed.runInInjectionContext(() =>
      roleGuard(route, {} as RouterStateSnapshot),
    );
    expect(authorized).toBe(true);

    currentUser.set({ ...signedInUser, perfil: 'LEITOR' });
    const forbidden = await TestBed.runInInjectionContext(() =>
      roleGuard(route, {} as RouterStateSnapshot),
    );
    expect(TestBed.inject(Router).serializeUrl(forbidden as UrlTree))
      .toBe('/');
  });

  it('protects the existing profile page and the login route is guest-only', () => {
    expect(routes.find((route) => route.path === 'perfil')?.canActivate).toContain(authGuard);
    expect(routes.find((route) => route.path === 'login')?.canActivate).toContain(guestGuard);
  });
});
