import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { AuthService } from '../../auth.service';

@Component({
  imports: [FormsModule],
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

  submit(): void {
    if (this.isSubmitting) return;

    if (!this.username.trim() || !this.password) {
      this.errorMessage = 'Informe seu login e sua senha.';
      return;
    }

    this.errorMessage = '';
    this.isSubmitting = true;
    this.auth.login({ login: this.username.trim(), senha: this.password }).subscribe({
      next: () => {
        this.isSubmitting = false;
        this.password = '';
        void this.router.navigateByUrl('/');
      },
      error: (error: unknown) => {
        this.isSubmitting = false;
        this.errorMessage =
          error instanceof HttpErrorResponse && error.status === 401
            ? 'Login ou senha inválidos.'
            : 'Não foi possível conectar ao serviço de autenticação. Tente novamente.';
      },
    });
  }
}
