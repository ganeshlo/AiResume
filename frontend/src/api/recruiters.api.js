import client from './client';

export const recruitersApi = {
  me:           ()              => client.get('/recruiters/me/'),
  updateMe:     (payload)       => client.patch('/recruiters/me/', payload),
  onboard:      (payload)       => client.post('/recruiters/onboarding/', payload),
};

export const companiesApi = {
  list:         (params)        => client.get('/companies/', { params }),
  retrieve:     (slug)          => client.get(`/companies/${slug}/`),
  create:       (payload)       => client.post('/companies/', payload),
  update:       (slug, payload) => client.patch(`/companies/${slug}/`, payload),
};
