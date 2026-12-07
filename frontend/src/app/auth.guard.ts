import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from './auth.service';

export const authGuard: CanActivateFn = async (_route, state) => {
  const auth = inject(AuthService);
  const router = inject(Router);
  await auth.initialize();
  if (auth.currentUser()) return true;

  return router.createUrlTree(['/login'], {
    queryParams: { returnUrl: state.url },
  });
};

export const guestGuard: CanActivateFn = async () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  await auth.initialize();
  return auth.currentUser()
    ? router.createUrlTree(['/'])
    : true;
};

export const roleGuard: CanActivateFn = async (route) => {
  const auth = inject(AuthService);
  const router = inject(Router);
  await auth.initialize();
  const user = auth.currentUser();
  if (!user) {
    return router.createUrlTree(['/login']);
  }

  const roles = route.data['roles'];
  return Array.isArray(roles) && roles.includes(user.perfil)
    ? true
    : router.createUrlTree(['/']);
}
