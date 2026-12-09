import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { AuthenticatedUser, AuthService } from '../../auth.service';
import { UserApi } from '../../user-api';
import { UserManagement } from './user-management';

describe('UserManagement', () => {
  let fixture: ComponentFixture<UserManagement>;
  let demoteWriter: ReturnType<typeof vi.fn>;
  let changeUserSituation: ReturnType<typeof vi.fn>;

  const reader: AuthenticatedUser = {
    id_usuario: 2,
    nome: 'Leitor',
    email: 'reader@example.com',
    login: 'reader',
    perfil: 'LEITOR',
    ativo: true,
  };
  const writer: AuthenticatedUser = {
    ...reader,
    id_usuario: 3,
    nome: 'Escritor',
    email: 'writer@example.com',
    login: 'writer',
    perfil: 'ESCRITOR',
  };
  const backoffice: AuthenticatedUser = {
    ...reader,
    id_usuario: 1,
    nome: 'BackOffice',
    email: 'admin@example.com',
    login: 'admin',
    perfil: 'BACKOFFICE',
  };

  beforeEach(async () => {
    demoteWriter = vi.fn((_userId: number) => of({ ...writer, perfil: 'LEITOR' as const }));
    changeUserSituation = vi.fn((_userId: number, ativo: boolean) => of({ ...reader, ativo }));

    await TestBed.configureTestingModule({
      imports: [UserManagement],
      providers: [
        provideRouter([]),
        {
          provide: AuthService,
          useValue: { currentUser: signal<AuthenticatedUser | null>(backoffice) },
        },
        {
          provide: UserApi,
          useValue: {
            listUsers: vi.fn(() => of([reader, writer, backoffice])),
            promoteReader: vi.fn(() => of(writer)),
            demoteWriter,
            changeUserSituation,
          },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(UserManagement);
    fixture.detectChanges();
  });

  it('demotes writers and does not offer a role action for BackOffice', () => {
    const rows = Array.from(fixture.nativeElement.querySelectorAll('tbody tr')) as HTMLTableRowElement[];
    const writerRow = rows.find((row) => row.textContent?.includes('writer'));
    const backofficeRow = rows.find((row) => row.textContent?.includes('admin'));
    const demoteButton = writerRow?.querySelector('button');

    expect(demoteButton?.textContent).toContain('Despromover');
    expect(backofficeRow?.querySelector('button')).toBeNull();

    demoteButton?.click();
    fixture.detectChanges();

    expect(demoteWriter).toHaveBeenCalledWith(writer.id_usuario);
    expect(writerRow?.textContent).toContain('Leitor');
    expect(fixture.nativeElement.textContent).toContain('Escritor agora tem perfil de leitor.');
  });

  it('lets BackOffice activate and deactivate other accounts, but not itself', () => {
    const rows = Array.from(fixture.nativeElement.querySelectorAll('tbody tr')) as HTMLTableRowElement[];
    const readerRow = rows.find((row) => row.textContent?.includes('reader'));
    const backofficeRow = rows.find((row) => row.textContent?.includes('admin'));
    const deactivateButton = Array.from(readerRow?.querySelectorAll('button') ?? []).find((button) =>
      button.textContent?.includes('Desativar'),
    );

    expect(backofficeRow?.querySelector('.situation-button')).toBeNull();
    deactivateButton?.click();
    fixture.detectChanges();

    expect(changeUserSituation).toHaveBeenCalledWith(reader.id_usuario, false);
    expect(readerRow?.textContent).toContain('Inativo');
    expect(fixture.nativeElement.textContent).toContain('Leitor foi desativado.');
    expect(readerRow?.querySelector('.situation-button')?.textContent).toContain('Ativar');
  });
});
