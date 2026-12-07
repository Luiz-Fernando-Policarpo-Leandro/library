import { TestBed } from '@angular/core/testing';
import { signal, WritableSignal } from '@angular/core';
import { provideRouter } from '@angular/router';
import { AuthService, AuthenticatedUser } from './auth.service';
import { App } from './app';

describe('App', () => {
  let currentUser: WritableSignal<AuthenticatedUser | null>;

  beforeEach(async () => {
    currentUser = signal<AuthenticatedUser | null>(null);
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: { currentUser, logout: vi.fn() } },
      ],
    }).compileComponents();
  });

  it('should create the app', () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance;
    expect(app).toBeTruthy();
  });

  it('should render the library navigation', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('.brand')?.textContent).toContain('Entrelinhas');
    expect(compiled.querySelector('router-outlet')).toBeTruthy();
  });

  it('shows the signed-in user and their role in the profile area', async () => {
    currentUser.set({ nome: 'Ana Leitora', perfil: 'LEITOR' });
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const profile = fixture.nativeElement.querySelector('.profile-area') as HTMLElement;

    expect(profile.textContent).toContain('Ana Leitora');
    expect(profile.querySelector('button')?.textContent).toContain('Sair');

    const roleLabels = [
      { perfil: 'LEITOR', label: 'Leitor' },
      { perfil: 'ESCRITOR', label: 'Escritor' },
      { perfil: 'BACKOFFICE', label: 'Backoffice' },
    ] as const;
    for (const role of roleLabels) {
      currentUser.set({ nome: 'Ana Leitora', perfil: role.perfil });
      fixture.detectChanges();
      expect(profile.textContent).toContain(role.label);
    }
  });
});
