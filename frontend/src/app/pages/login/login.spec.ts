import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Router } from '@angular/router';
import { provideRouter } from '@angular/router';
import { Login } from './login';
import { AuthService } from '../../auth.service';

describe('Login', () => {
  let component: Login;
  let fixture: ComponentFixture<Login>;
  let http: HttpTestingController;
  let auth: AuthService;
  let navigateByUrl: ReturnType<typeof vi.spyOn>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [Login],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    }).compileComponents();

    fixture = TestBed.createComponent(Login);
    component = fixture.componentInstance;
    http = TestBed.inject(HttpTestingController);
    auth = TestBed.inject(AuthService);
    navigateByUrl = vi.spyOn(TestBed.inject(Router), 'navigateByUrl').mockResolvedValue(true);
    await fixture.whenStable();
  });

  afterEach(() => http.verify());

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('authenticates and navigates to the catalog', () => {
    component.username = 'leitor';
    component.password = 'Senha123';

    component.submit();

    const request = http.expectOne('http://localhost:8000/api/auth/login');
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual({ login: 'leitor', senha: 'Senha123' });
    request.flush({
      access_token: 'token-de-teste',
      token_type: 'bearer',
      usuario: {
        id_usuario: 1,
        nome: 'Leitor Teste',
        email: 'leitor@example.com',
        login: 'leitor',
        perfil: 'LEITOR',
        ativo: true,
      },
    });

    expect(auth.getAccessToken()).toBe('token-de-teste');
    expect(auth.currentUser()).toEqual({
      id_usuario: 1,
      nome: 'Leitor Teste',
      email: 'leitor@example.com',
      login: 'leitor',
      perfil: 'LEITOR',
      ativo: true,
    });
    expect(component.password).toBe('');
    expect(navigateByUrl).toHaveBeenCalledWith('/');
  });

  it('shows an error and does not keep a token when credentials are rejected', () => {
    component.username = 'leitor';
    component.password = 'senha-incorreta';

    component.submit();
    http.expectOne('http://localhost:8000/api/auth/login').flush(
      { detail: 'Login ou senha invalidos' },
      { status: 401, statusText: 'Unauthorized' },
    );

    expect(component.errorMessage).toBe('Login ou senha inválidos.');
    expect(auth.getAccessToken()).toBeNull();
    expect(component.isSubmitting).toBe(false);
    expect(navigateByUrl).not.toHaveBeenCalled();
  });

  it('requires both login and password before making a request', () => {
    component.username = '   ';
    component.password = '';

    component.submit();

    expect(component.errorMessage).toBe('Informe seu login e sua senha.');
    expect(http.match(() => true)).toHaveLength(0);
  });
});
