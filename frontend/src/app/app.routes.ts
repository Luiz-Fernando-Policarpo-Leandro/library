import { Routes } from '@angular/router';
import { BookDetail } from './pages/book-detail/book-detail';
import { BookForm } from './pages/book-form/book-form';
import { BookManagement } from './pages/book-management/book-management';
import { Catalog } from './pages/catalog/catalog';
import { Favorites } from './pages/favorites/favorites';
import { Login } from './pages/login/login';
import { Profile } from './pages/profile/profile';
import { Register } from './pages/register/register';
import { UserManagement } from './pages/user-management/user-management';
import { authGuard, guestGuard, roleGuard } from './auth.guard';
import { BackofficeRegister } from './pages/backoffice-register/backoffice-register';

export const routes: Routes = [
  { path: '', component: Catalog, title: 'Entrelinhas | Explore livros' },
  { path: 'cadastro', component: Register, canActivate: [guestGuard], title: 'Criar conta | Entrelinhas' },
  { path: 'login', component: Login, canActivate: [guestGuard], title: 'Entrar | Entrelinhas' },
  { path: 'perfil', component: Profile, canActivate: [authGuard], title: 'Meu perfil | Entrelinhas' },
  { path: 'perfil/:id/livros', component: BookManagement, title: 'Livros do autor | Entrelinhas' },
  { path: 'perfil/:id', component: Profile, title: 'Perfil do usuário | Entrelinhas' },
  {
    path: 'favoritos',
    component: Favorites,
    canActivate: [roleGuard],
    data: { roles: ['LEITOR', 'ESCRITOR'] },
    title: 'Meus favoritos | Entrelinhas',
  },
  {
    path: 'meus-livros',
    component: BookManagement,
    canActivate: [roleGuard],
    data: { roles: ['ESCRITOR'] },
    title: 'Meus livros | Entrelinhas',
  },
  {
    path: 'backoffice/livros',
    component: BookManagement,
    canActivate: [roleGuard],
    data: { roles: ['BACKOFFICE'] },
    title: 'Gestão de publicações | Entrelinhas',
  },
  {
    path: 'backoffice/usuarios',
    component: UserManagement,
    canActivate: [roleGuard],
    data: { roles: ['BACKOFFICE'] },
    title: 'Gestão de usuários | Entrelinhas',
  },
  {
    path: 'backoffice/escritores/novo',
    component: BackofficeRegister,
    canActivate: [roleGuard],
    data: { roles: ['BACKOFFICE'] },
    title: 'Cadastrar escritor | Entrelinhas',
  },
  {
    path: 'livros/novo',
    component: BookForm,
    canActivate: [roleGuard],
    data: { roles: ['ESCRITOR', 'BACKOFFICE'] },
    title: 'Cadastrar livro | Entrelinhas',
  },
  {
    path: 'livros/:id/editar',
    component: BookForm,
    canActivate: [roleGuard],
    data: { roles: ['ESCRITOR', 'BACKOFFICE'] },
    title: 'Editar publicação | Entrelinhas',
  },
  { path: 'livros/:id', component: BookDetail, title: 'Detalhes do livro | Entrelinhas' },
  { path: '**', redirectTo: '' },
];
