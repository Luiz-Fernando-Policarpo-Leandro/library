import { HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import {
  FormControl,
  FormGroup,
  ReactiveFormsModule,
  Validators,
} from '@angular/forms';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { EMPTY, switchMap } from 'rxjs';
import { AuthService, UserRole } from '../../auth.service';
import { UserApi, UserProfile } from '../../user-api';

@Component({
  imports: [ReactiveFormsModule, RouterLink],
  selector: 'app-profile',
  styleUrl: './profile.css',
  templateUrl: './profile.html',
})
export class Profile implements OnInit {
  readonly auth = inject(AuthService);
  readonly profile = signal<UserProfile | null>(null);
  readonly loading = signal(true);
  readonly hasError = signal(false);
  readonly changingPassword = signal(false);
  readonly passwordMessage = signal('');
  readonly passwordError = signal('');
  logoutError = '';
  private readonly route = inject(ActivatedRoute);
  private readonly destroyRef = inject(DestroyRef);
  private readonly userApi = inject(UserApi);
  private readonly router = inject(Router);

  readonly passwordForm = new FormGroup({
    senhaAtual: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.maxLength(128)],
    }),
    novaSenha: new FormControl('', {
      nonNullable: true,
      validators: [
        Validators.required,
        Validators.minLength(8),
        Validators.maxLength(128),
        Validators.pattern(/^(?=.*[A-Za-z])(?=.*\d).+$/),
      ],
    }),
  });

  get isOwnProfile(): boolean {
    return this.auth.currentUser()?.id_usuario === this.profile()?.id_usuario;
  }

  ngOnInit(): void {
    this.route.paramMap
      .pipe(
        switchMap((params) => {
          const routeId = params.get('id');
          const userId =
            routeId === null
              ? this.auth.currentUser()?.id_usuario
              : Number(routeId);
          this.profile.set(null);
          this.loading.set(true);
          this.hasError.set(false);

          if (userId === undefined || !Number.isInteger(userId) || userId < 1) {
            this.loading.set(false);
            this.hasError.set(true);
            return EMPTY;
          }

          return this.userApi.getProfile(userId);
        }),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe({
        next: (result) => {
          this.profile.set(result);
          this.loading.set(false);
        },
        error: () => {
          this.hasError.set(true);
          this.loading.set(false);
        },
      });
  }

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

  changePassword(): void {
    if (this.changingPassword()) return;
    this.passwordMessage.set('');
    this.passwordError.set('');

    if (this.passwordForm.invalid) {
      this.passwordForm.markAllAsTouched();
      return;
    }

    const { senhaAtual, novaSenha } = this.passwordForm.getRawValue();
    this.changingPassword.set(true);
    this.auth.changePassword(senhaAtual, novaSenha).subscribe({
      next: () => {
        this.changingPassword.set(false);
        this.passwordForm.reset();
        void this.router.navigateByUrl('/login');
      },
      error: (error: unknown) => {
        this.changingPassword.set(false);
        this.passwordError.set(
          error instanceof HttpErrorResponse && error.status === 400
            ? 'A senha atual está incorreta.'
            : 'Não foi possível alterar a senha. Tente novamente.',
        );
      },
    });
  }
}
