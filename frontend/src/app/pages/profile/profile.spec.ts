import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal, WritableSignal } from '@angular/core';
import { provideRouter, Router } from '@angular/router';
import { of } from 'rxjs';
import { AuthenticatedUser, AuthService } from '../../auth.service';
import { Profile } from './profile';

describe('Profile', () => {
  let fixture: ComponentFixture<Profile>;
  let currentUser: WritableSignal<AuthenticatedUser | null>;
  let logout: ReturnType<typeof vi.fn>;

  beforeEach(async () => {
    currentUser = signal<AuthenticatedUser | null>({
      id_usuario: 7,
      nome: 'Ana Leitora',
      email: 'ana@example.com',
      login: 'ana',
      perfil: 'LEITOR',
      ativo: true,
    });
    logout = vi.fn(() => of(void 0));

    await TestBed.configureTestingModule({
      imports: [Profile],
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: { currentUser, logout } },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(Profile);
    fixture.detectChanges();
  });

  it('shows the authenticated user data and account status', () => {
    const page = fixture.nativeElement as HTMLElement;

    expect(page.textContent).toContain('Ana Leitora');
    expect(page.textContent).toContain('ana@example.com');
    expect(page.textContent).toContain('ana');
    expect(page.textContent).toContain('Leitor');
    expect(page.textContent).toContain('Ativa');
    expect(page.querySelector('.profile-actions .logout-button')).toBeTruthy();
  });

  it('clears the session and navigates to login when signing out', () => {
    const navigateByUrl = vi.spyOn(TestBed.inject(Router), 'navigateByUrl').mockResolvedValue(true);

    fixture.nativeElement.querySelector('.logout-button').click();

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
