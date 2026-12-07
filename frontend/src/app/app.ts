import { Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService, UserRole } from './auth.service';

@Component({
  imports: [RouterLink, RouterLinkActive, RouterOutlet],
  selector: 'app-root',
  templateUrl: './app.html',
})
export class App {
  readonly auth = inject(AuthService);

  roleLabel(role: UserRole): string {
    const labels: Record<UserRole, string> = {
      LEITOR: 'Leitor',
      ESCRITOR: 'Escritor',
      BACKOFFICE: 'Backoffice',
    };
    return labels[role];
  }
}
