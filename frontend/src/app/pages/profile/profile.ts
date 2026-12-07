import { Component, inject } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { AuthService, UserRole } from '../../auth.service';

@Component({
  imports: [RouterLink],
  selector: 'app-profile',
  styleUrl: './profile.css',
  templateUrl: './profile.html',
})
export class Profile {
  readonly auth = inject(AuthService);
  logoutError = '';
  private readonly router = inject(Router);

  roleLabel(role: UserRole): string {
    const labels: Record<UserRole, string> = {
      LEITOR: 'Leitor',
      ESCRITOR: 'Escritor',
      BACKOFFICE: 'Backoffice',
    };
    return labels[role];
  }

  logout(): void {
    this.logoutError = '';
    this.auth.logout().subscribe({
      next: () => void this.router.navigateByUrl('/login'),
      error: () => {
        this.logoutError = 'Não foi possível encerrar a sessão. Tente novamente.';
      },
    });
  }
}
