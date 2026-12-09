import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';
import { UserApi } from '../../user-api';
import { RegistrationForm } from './registration-form';

describe('RegistrationForm', () => {
  let fixture: ComponentFixture<RegistrationForm>;
  let users: { registerReader: ReturnType<typeof vi.fn>; createWriter: ReturnType<typeof vi.fn> };

  beforeEach(async () => {
    users = {
      registerReader: vi.fn(() => of({})),
      createWriter: vi.fn(() => of({})),
    };
    await TestBed.configureTestingModule({
      imports: [RegistrationForm],
      providers: [{ provide: UserApi, useValue: users }, provideRouter([])],
    }).compileComponents();
    fixture = TestBed.createComponent(RegistrationForm);
    fixture.detectChanges();
  });

  it('submits valid reader data and shows success feedback', () => {
    fixture.componentInstance.form.setValue({
      nome: 'Leitor de Teste',
      email: 'leitor@example.com',
      login: 'leitor',
      senha: 'senha-segura123',
    });

    fixture.componentInstance.submit();

    expect(users.registerReader).toHaveBeenCalledWith({
      nome: 'Leitor de Teste',
      email: 'leitor@example.com',
      login: 'leitor',
      senha: 'senha-segura123',
    });
    expect(fixture.componentInstance.successMessage()).toContain('Cadastro realizado');
  });

  it('does not send invalid data and reports duplicate accounts', () => {
    fixture.componentInstance.submit();
    expect(users.registerReader).not.toHaveBeenCalled();

    users.registerReader.mockReturnValueOnce(
      throwError(() => new HttpErrorResponse({ status: 409 })),
    );
    fixture.componentInstance.form.setValue({
      nome: 'Leitor de Teste',
      email: 'leitor@example.com',
      login: 'leitor',
      senha: 'senha-segura123',
    });
    fixture.componentInstance.submit();

    expect(fixture.componentInstance.errorMessage()).toContain('já está cadastrado');
  });
});
