import { Routes } from '@angular/router';
import { BookDetail } from './pages/book-detail/book-detail';
import { Catalog } from './pages/catalog/catalog';
import { Login } from './pages/login/login';
import { Profile } from './pages/profile/profile';

export const routes: Routes = [
  { path: '', component: Catalog, title: 'Entrelinhas | Explore livros' },
  { path: 'livros/:id', component: BookDetail, title: 'Detalhes do livro | Entrelinhas' },
  { path: 'login', component: Login, title: 'Entrar | Entrelinhas' },
  { path: 'perfil', component: Profile, title: 'Meu perfil | Entrelinhas' },
  { path: '**', redirectTo: '' },
];
