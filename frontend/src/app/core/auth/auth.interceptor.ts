import { HttpInterceptorFn } from '@angular/common/http';
import { environment } from '../../../environments/environment';

export const authInterceptor: HttpInterceptorFn = (request, next) => {
  const apiBase = environment.apiBaseUrl.replace(/\/$/, '');
  const aiBase = environment.aiServiceUrl.replace(/\/$/, '');
  if (
    (!request.url.startsWith(`${apiBase}/`) && !request.url.startsWith(`${aiBase}/ai/`)) ||
    request.url.includes('/auth/login') ||
    request.url.includes('/auth/register')
  ) {
    return next(request);
  }

  const token = localStorage.getItem('oral_exam_access_token');
  if (!token) return next(request);

  return next(
    request.clone({
      setHeaders: { Authorization: `Bearer ${token}` },
    }),
  );
};
