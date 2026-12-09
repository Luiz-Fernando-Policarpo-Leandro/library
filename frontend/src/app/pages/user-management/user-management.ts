import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { AuthenticatedUser, AuthService, UserRole } from '../../auth.service';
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
  private readonly auth = inject(AuthService);
  private readonly destroyRef = inject(DestroyRef);

  readonly users = signal<AuthenticatedUser[]>([]);
  readonly loading = signal(true);
  readonly hasError = signal(false);
  readonly busyUserId = signal<number | null>(null);
  readonly message = signal('');
  readonly errorMessage = signal('');
  readonly passwordDialogUser = signal<AuthenticatedUser | null>(null);
  readonly newPassword = signal('');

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

  isCurrentUser(user: AuthenticatedUser): boolean {
    return this.auth.currentUser()?.id_usuario === user.id_usuario;
  }

  promote(user: AuthenticatedUser): void {
    if (user.perfil === 'BACKOFFICE' || this.busyUserId() !== null) return;
    this.busyUserId.set(user.id_usuario);
    this.message.set('');
    this.errorMessage.set('');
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
          this.errorMessage.set('Não foi possível promover este leitor.');
          this.busyUserId.set(null);
        },
      });
  }

  demote(user: AuthenticatedUser): void {
    if (user.perfil !== 'ESCRITOR' || this.busyUserId() !== null) return;
    this.busyUserId.set(user.id_usuario);
    this.message.set('');
    this.errorMessage.set('');
    this.api
      .demoteWriter(user.id_usuario)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (demoted) => {
          this.users.update((users) =>
            users.map((item) => item.id_usuario === demoted.id_usuario ? demoted : item),
          );
          this.message.set(`${demoted.nome} agora tem perfil de leitor.`);
          this.busyUserId.set(null);
        },
        error: () => {
          this.errorMessage.set('Não foi possível despromover este escritor.');
          this.busyUserId.set(null);
        },
      });
  }

  toggleSituation(user: AuthenticatedUser): void {
    if (this.busyUserId() !== null || this.isCurrentUser(user)) return;
    this.busyUserId.set(user.id_usuario);
    this.message.set('');
    this.errorMessage.set('');
    this.api
      .changeUserSituation(user.id_usuario, !user.ativo)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (updated) => {
          this.users.update((users) =>
            users.map((item) => item.id_usuario === updated.id_usuario ? updated : item),
          );
          this.message.set(
            updated.ativo
              ? `${updated.nome} foi ativado.`
              : `${updated.nome} foi desativado.`,
          );
          this.busyUserId.set(null);
        },
        error: () => {
          this.errorMessage.set('Não foi possível alterar a situação deste usuário.');
          this.busyUserId.set(null);
        },
      });
  }

  openPasswordDialog(user: AuthenticatedUser): void {
    this.passwordDialogUser.set(user);
    this.newPassword.set('');
    this.errorMessage.set('');
  }

  closePasswordDialog(): void {
    this.passwordDialogUser.set(null);
    this.newPassword.set('');
  }

  updateNewPassword(value: string): void {
    this.newPassword.set(value);
  }

  confirmPasswordReset(): void {
    const user = this.passwordDialogUser();
    const password = this.newPassword().trim();
    if (!user || password.length < 8 || this.busyUserId() !== null) {
      this.errorMessage.set('A nova senha deve ter ao menos 8 caracteres.');
      return;
    }
    if (!/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      this.errorMessage.set('A nova senha deve conter ao menos uma letra e um número.');
      return;
    }

    this.busyUserId.set(user.id_usuario);
    this.errorMessage.set('');
    this.api
      .resetUserPassword(user.id_usuario, password)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (updated) => {
          this.users.update((users) =>
            users.map((item) => item.id_usuario === updated.id_usuario ? updated : item),
          );
          this.busyUserId.set(null);
          this.closePasswordDialog();
          this.message.set(`Senha de ${updated.nome} redefinida.`);
        },
        error: () => {
          this.errorMessage.set('Não foi possível redefinir a senha deste usuário.');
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
