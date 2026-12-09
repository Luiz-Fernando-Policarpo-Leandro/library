import { ComponentFixture, TestBed } from '@angular/core/testing';
import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Router } from '@angular/router';
import { provideRouter } from '@angular/router';
import { Login } from './login';
import { AuthService } from '../../auth.service';
import { authInterceptor } from '../../auth.interceptor';

const user = {
  id_usuario: 1,
  nome: 'Leitor Teste',
  email: 'leitor@example.com',
  login: 'leitor',
  perfil: 'LEITOR',
  ativo: true,
} as const;

describe('Login', () => {
  let component: Login;
  let fixture: ComponentFixture<Login>;
  let http: HttpTestingController;
  let auth: AuthService;
  let navigateByUrl: ReturnType<typeof vi.spyOn>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [Login],
      providers: [
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
        provideRouter([]),
      ],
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
    expect(request.request.withCredentials).toBe(true);
    request.flush(user);

    expect(auth.currentUser()).toEqual(user);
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
    expect(auth.currentUser()).toBeNull();
    expect(component.isSubmitting).toBe(false);
    expect(navigateByUrl).not.toHaveBeenCalled();
  });

  it('restores a session once from the HttpOnly-cookie-backed endpoint', async () => {
    const initialization = auth.initialize();
    expect(auth.initialize()).toBe(initialization);
    const request = http.expectOne('http://localhost:8000/api/auth/me');
    expect(request.request.withCredentials).toBe(true);
    request.flush(user);

    await initialization;
    expect(auth.currentUser()).toEqual(user);
    expect(auth.initialized()).toBe(true);
    http.expectNone('http://localhost:8000/api/auth/me');
  });

  it('treats a 401 from session recovery as an unauthenticated user', async () => {
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const initialization = auth.initialize();
    http.expectOne('http://localhost:8000/api/auth/me').flush(
      { detail: 'Unauthorized' },
      { status: 401, statusText: 'Unauthorized' },
    );

    await initialization;
    expect(auth.currentUser()).toBeNull();
    expect(auth.initialized()).toBe(true);
    expect(auth.initializationError()).toBe(false);
    expect(navigate).not.toHaveBeenCalled();
  });

  it('clears an expired session and redirects after a protected API 401', async () => {
    const initialization = auth.initialize();
    http.expectOne('http://localhost:8000/api/auth/me').flush(user);
    await initialization;
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);

    const client = TestBed.inject(HttpClient);
    client.get('http://localhost:8000/api/favorites').subscribe({ error: () => undefined });
    const request = http.expectOne('http://localhost:8000/api/favorites');
    expect(request.request.withCredentials).toBe(true);
    request.flush({ detail: 'Unauthorized' }, { status: 401, statusText: 'Unauthorized' });

    expect(auth.currentUser()).toBeNull();
    expect(navigate).toHaveBeenCalledWith(['/login'], {
      queryParams: { returnUrl: '/' },
    });
  });

  it('posts logout to the backend and clears the user after success', () => {
    auth.login({ login: 'leitor', senha: 'Senha123' }).subscribe();
    http.expectOne('http://localhost:8000/api/auth/login').flush(user);
    auth.logout().subscribe();
    const request = http.expectOne('http://localhost:8000/api/auth/logout');
    expect(request.request.withCredentials).toBe(true);
    request.flush(null);

    expect(auth.currentUser()).toBeNull();
  });

  it('requires both login and password before making a request', () => {
    component.username = '   ';
    component.password = '';

    component.submit();

    expect(component.errorMessage).toBe('Informe seu login e sua senha.');
    expect(http.match(() => true)).toHaveLength(0);
  });
});
