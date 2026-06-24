import client from './client';

export const jobsApi = {
  list:        (params)        => client.get('/jobs/', { params }),
  retrieve:    (id)            => client.get(`/jobs/${id}/`),
  create:      (payload)       => client.post('/jobs/', payload),
  update:      (id, payload)   => client.patch(`/jobs/${id}/`, payload),
  remove:      (id)            => client.delete(`/jobs/${id}/`),
  publish:     (id)            => client.post(`/jobs/${id}/publish/`),
  close:       (id)            => client.post(`/jobs/${id}/close/`),
  candidates:  (id)            => client.get(`/jobs/${id}/candidates/`),
  aiGenerate:  (payload)       => client.post('/ai/jd/generate/', payload),
};
