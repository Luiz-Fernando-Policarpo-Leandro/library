import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal, WritableSignal } from '@angular/core';
import { provideRouter } from '@angular/router';
import { Router } from '@angular/router';
import { AuthenticatedUser, AuthService } from '../../auth.service';
import { Profile } from './profile';

describe('Profile', () => {
  let fixture: ComponentFixture<Profile>;
  let currentUser: WritableSignal<AuthenticatedUser | null>;
  let logout: ReturnType<typeof vi.fn>;
  let navigateByUrl: ReturnType<typeof vi.spyOn>;

  beforeEach(async () => {
    logout = vi.fn();
    currentUser = signal<AuthenticatedUser | null>({
      id_usuario: 7,
      nome: 'Ana Leitora',
      email: 'ana@example.com',
      login: 'ana',
      perfil: 'LEITOR',
      ativo: true,
    });

    await TestBed.configureTestingModule({
      imports: [Profile],
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: { currentUser, logout } },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(Profile);
    navigateByUrl = vi.spyOn(TestBed.inject(Router), 'navigateByUrl').mockResolvedValue(true);
    fixture.detectChanges();
  });

  it('shows the authenticated user data and account status', () => {
    const page = fixture.nativeElement as HTMLElement;

    expect(page.textContent).toContain('Ana Leitora');
    expect(page.textContent).toContain('ana@example.com');
    expect(page.textContent).toContain('ana');
    expect(page.textContent).toContain('Leitor');
    expect(page.textContent).toContain('Ativa');
    expect(page.querySelector('.logout-button')).toBeTruthy();
  });

  it('ends the session from the profile page', () => {
    const button = fixture.nativeElement.querySelector('.logout-button') as HTMLButtonElement;
    button.click();

    expect(logout).toHaveBeenCalledOnce();
    expect(navigateByUrl).toHaveBeenCalledWith('/login');
  });

  it('prompts unauthenticated visitors to log in', () => {
    currentUser.set(null);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('Entre para ver seu perfil');
    expect(fixture.nativeElement.querySelector('a[href="/login"]')).toBeTruthy();
  });
});
