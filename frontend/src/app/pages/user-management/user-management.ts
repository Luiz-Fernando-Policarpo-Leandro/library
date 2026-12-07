import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { AuthenticatedUser, UserRole } from '../../auth.service';
import { UserApi } from '../../user-api';

@Component({
  selector: 'app-user-management',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './user-management.html',
  styleUrl: './user-management.css',
})
export class UserManagement implements OnInit {
  private readonly api = inject(UserApi);
  private readonly destroyRef = inject(DestroyRef);

  readonly users = signal<AuthenticatedUser[]>([]);
  readonly loading = signal(true);
  readonly hasError = signal(false);
  readonly busyUserId = signal<number | null>(null);
  readonly message = signal('');

  ngOnInit(): void {
    this.loadUsers();
  }

  roleLabel(role: UserRole): string {
    const labels: Record<UserRole, string> = {
      LEITOR: 'Leitor',
      ESCRITOR: 'Escritor',
      BACKOFFICE: 'BackOffice',
    };
    return labels[role];
  }

  promote(user: AuthenticatedUser): void {
    if (user.perfil !== 'LEITOR' || this.busyUserId() !== null) return;
    this.busyUserId.set(user.id_usuario);
    this.message.set('');
    this.api
      .promoteReader(user.id_usuario)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (promoted) => {
          this.users.update((users) =>
            users.map((item) => item.id_usuario === promoted.id_usuario ? promoted : item),
          );
          this.message.set(`${promoted.nome} agora tem perfil de escritor.`);
          this.busyUserId.set(null);
        },
        error: () => {
          this.message.set('Não foi possível promover este leitor.');
          this.busyUserId.set(null);
        },
      });
  }

  private loadUsers(): void {
    this.api
      .listUsers()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (users) => {
          this.users.set(users);
          this.loading.set(false);
        },
        error: () => {
          this.hasError.set(true);
          this.loading.set(false);
        },
      });
  }
}
