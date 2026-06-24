import client from './client';

export const authApi = {
  register: (payload)        => client.post('/auth/register/', payload),
  login:    (credentials)    => client.post('/auth/login/', credentials),
  refresh:  (refresh)        => client.post('/auth/token/refresh/', { refresh }),
  logout:   (refresh)        => client.post('/auth/logout/', { refresh }),
  me:       ()               => client.get('/auth/me/'),
  verifyEmail: (token)       => client.post('/auth/verify-email/', { token }),
  forgotPassword: (email)    => client.post('/auth/password/forgot/', { email }),
  resetPassword: (token, newPassword) =>
    client.post('/auth/password/reset/', { token, new_password: newPassword }),
};
