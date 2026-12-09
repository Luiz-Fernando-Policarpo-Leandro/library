import { HttpErrorResponse } from '@angular/common/http';
import { Component, Input, inject, signal } from '@angular/core';
import {
  FormControl,
  FormGroup,
  ReactiveFormsModule,
  Validators,
} from '@angular/forms';
import { RouterLink } from '@angular/router';
import { finalize } from 'rxjs';
import { UserApi, UserCredentials } from '../../user-api';

@Component({
  selector: 'app-registration-form',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './registration-form.html',
  styleUrl: './registration-form.css',
})
export class RegistrationForm {
  @Input() role: 'LEITOR' | 'ESCRITOR' = 'LEITOR';

  private readonly users = inject(UserApi);
  readonly submitting = signal(false);
  readonly errorMessage = signal('');
  readonly successMessage = signal('');
  readonly form = new FormGroup({
    nome: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.maxLength(150)],
    }),
    email: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.email],
    }),
    login: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.minLength(3), Validators.maxLength(100)],
    }),
    senha: new FormControl('', {
      nonNullable: true,
      validators: [
        Validators.required,
        Validators.minLength(8),
        Validators.maxLength(128),
        Validators.pattern(/^(?=.*[A-Za-z])(?=.*\d).+$/),
      ],
    }),
  });

  submit(): void {
    if (this.submitting()) return;
    this.errorMessage.set('');
    this.successMessage.set('');
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.submitting.set(true);
    const user: UserCredentials = this.form.getRawValue();
    const request = this.role === 'ESCRITOR'
      ? this.users.createWriter(user)
      : this.users.registerReader(user);
    request
      .pipe(finalize(() => this.submitting.set(false)))
      .subscribe({
        next: () => {
          this.successMessage.set(
            this.role === 'ESCRITOR'
              ? 'Escritor cadastrado com sucesso.'
              : 'Cadastro realizado com sucesso. Agora você pode entrar.',
          );
          this.form.reset();
        },
        error: (error: unknown) => {
          this.errorMessage.set(
            error instanceof HttpErrorResponse && error.status === 409
              ? 'Este login ou e-mail já está cadastrado.'
              : 'Não foi possível concluir o cadastro. Confira os dados e tente novamente.',
          );
        },
      });
  }
}
