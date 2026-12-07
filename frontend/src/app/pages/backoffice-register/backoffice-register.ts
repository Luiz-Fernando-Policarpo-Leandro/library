import { Component } from '@angular/core';
import { RegistrationForm } from '../registration-form/registration-form';

@Component({
  imports: [RegistrationForm],
  selector: 'app-backoffice-register',
  styleUrl: './backoffice-register.css',
  templateUrl: './backoffice-register.html',
})
export class BackofficeRegister {}
