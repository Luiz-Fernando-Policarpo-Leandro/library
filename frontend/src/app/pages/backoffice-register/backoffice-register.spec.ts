import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { BackofficeRegister } from './backoffice-register';

describe('BackofficeRegister', () => {
  let component: BackofficeRegister;
  let fixture: ComponentFixture<BackofficeRegister>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [BackofficeRegister],
      providers: [provideHttpClient(), provideRouter([])],
    }).compileComponents();

    fixture = TestBed.createComponent(BackofficeRegister);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
