import { Component } from '@angular/core';
import { RegistrationForm } from '../registration-form/registration-form';

@Component({
  imports: [RegistrationForm],
  selector: 'app-register',
  styleUrl: './register.css',
  templateUrl: './register.html',
})
export class Register {}
