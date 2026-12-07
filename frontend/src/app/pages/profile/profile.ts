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
    this.auth.logout();
    void this.router.navigateByUrl('/login');
  }
}
