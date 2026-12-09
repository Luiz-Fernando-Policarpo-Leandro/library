import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectorRef, Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { AuthService } from '../../auth.service';

@Component({
  imports: [FormsModule, RouterLink],
  selector: 'app-login',
  styleUrl: './login.css',
  templateUrl: './login.html',
})
export class Login {
  username = '';
  password = '';
  errorMessage = '';
  isSubmitting = false;

  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  private readonly cdr = inject(ChangeDetectorRef);

  submit(): void {
    if (this.isSubmitting) return;

    if (!this.username.trim() || !this.password) {
      this.errorMessage = 'Informe seu login e sua senha.';
      this.cdr.detectChanges();
      return;
    }

    this.errorMessage = '';
    this.isSubmitting = true;

    this.auth
      .login({
        login: this.username.trim(),
        senha: this.password,
      })
      .subscribe({
        next: () => {
          this.isSubmitting = false;
          this.password = '';

          const returnUrl = this.route.snapshot.queryParamMap.get('returnUrl');

          void this.router.navigateByUrl(
            returnUrl?.startsWith('/') && !returnUrl.startsWith('//') ? returnUrl : '/',
          );
        },

        error: (error: unknown) => {
          this.isSubmitting = false;

          this.errorMessage =
            error instanceof HttpErrorResponse && error.status === 401
              ? 'Login ou senha inválidos.'
              : 'Não foi possível conectar ao serviço de autenticação. Tente novamente.';

          this.cdr.detectChanges();
        },
      });
  }
}
