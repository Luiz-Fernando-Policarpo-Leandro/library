import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal, WritableSignal } from '@angular/core';
import { ActivatedRoute, convertToParamMap, provideRouter, Router } from '@angular/router';
import { BehaviorSubject, of } from 'rxjs';
import { AuthenticatedUser, AuthService } from '../../auth.service';
import { UserApi, UserProfile } from '../../user-api';
import { Profile } from './profile';

describe('Profile', () => {
  let fixture: ComponentFixture<Profile>;
  let currentUser: WritableSignal<AuthenticatedUser | null>;
  let routeParams: BehaviorSubject<ReturnType<typeof convertToParamMap>>;
  let profileData: UserProfile;
  let getProfile: ReturnType<typeof vi.fn>;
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
    profileData = {
      id_usuario: 7,
      nome: 'Ana Leitora',
      email: 'ana@example.com',
      login: 'ana',
      perfil: 'LEITOR',
      ativo: true,
    };
    routeParams = new BehaviorSubject(convertToParamMap({}));
    getProfile = vi.fn((_id: number) => of(profileData));
    logout = vi.fn(() => of(void 0));

    await TestBed.configureTestingModule({
      imports: [Profile],
      providers: [
        provideRouter([]),
        { provide: ActivatedRoute, useValue: { paramMap: routeParams.asObservable() } },
        { provide: AuthService, useValue: { currentUser, logout } },
        { provide: UserApi, useValue: { getProfile } },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(Profile);
    fixture.detectChanges();
  });

  it('shows the profile data and account status returned by the API', () => {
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

  it('shows public profiles without private data to unauthenticated visitors', () => {
    currentUser.set(null);
    profileData = {
      id_usuario: 8,
      nome: 'Escritor Público',
      login: 'escritor',
      perfil: 'ESCRITOR',
    };
    routeParams.next(convertToParamMap({ id: '8' }));
    fixture.detectChanges();

    const page = fixture.nativeElement as HTMLElement;
    expect(getProfile).toHaveBeenLastCalledWith(8);
    expect(page.textContent).toContain('Escritor Público');
    expect(page.textContent).not.toContain('E-mail');
    expect(page.textContent).not.toContain('Situação da conta');
    expect(page.querySelector('.logout-button')).toBeNull();
    expect(page.querySelector('a[href="/perfil/8/livros"]')?.textContent).toContain(
      'Livros do autor',
    );
    expect(fixture.nativeElement.querySelector('a[href="/login"]')).toBeTruthy();
  });

  it('links the writer’s own profile to their book list', () => {
    currentUser.set({
      id_usuario: 8,
      nome: 'Escritor',
      email: 'writer@example.com',
      login: 'writer',
      perfil: 'ESCRITOR',
      ativo: true,
    });
    profileData = {
      id_usuario: 8,
      nome: 'Escritor',
      email: 'writer@example.com',
      login: 'writer',
      perfil: 'ESCRITOR',
      ativo: true,
    };
    routeParams.next(convertToParamMap({ id: '8' }));
    fixture.detectChanges();

    const links = fixture.nativeElement.querySelectorAll('a[href="/perfil/8/livros"]');
    expect(links.length).toBe(1);
    expect(links[0].textContent).toContain('Meus livros');
  });
});
