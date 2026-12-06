import { Routes } from '@angular/router';
import { BookDetail } from './pages/book-detail/book-detail';
import { Catalog } from './pages/catalog/catalog';

export const routes: Routes = [
  { path: '', component: Catalog, title: 'Entrelinhas | Explore livros' },
  { path: 'livros/:id', component: BookDetail, title: 'Detalhes do livro | Entrelinhas' },
  { path: '**', redirectTo: '' },
];
