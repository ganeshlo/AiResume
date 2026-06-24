import client from './client';

export const resumesApi = {
  // CRUD
  list:         ()                   => client.get('/resumes/'),
  retrieve:     (id)                 => client.get(`/resumes/${id}/`),
  upload:       (formData)           => client.post('/resumes/', formData, {
                                          headers: { 'Content-Type': 'multipart/form-data' },
                                        }),
  remove:       (id)                 => client.delete(`/resumes/${id}/`),
  setPrimary:   (id)                 => client.post(`/resumes/${id}/set-primary/`),

  // Built resumes (in-app editor)
  build:        (payload)            => client.post('/resumes/build/', payload),
  update:       (id, payload)        => client.patch(`/resumes/${id}/`, payload),

  // Templates registry
  templates:    ()                   => client.get('/resumes/templates/'),

  // Server-rendered preview URL (HTML) — use as iframe src.
  // Note: client.defaults.baseURL ends in `/api/v1`.
  renderUrl:    (id)                 => `${client.defaults.baseURL || ''}/resumes/${id}/render/`,

  // Fetch the rendered HTML as a string (for iframe `srcDoc`, since the
  // endpoint requires the Authorization header).
  renderHtml:   (id)                 => client.get(`/resumes/${id}/render/`, {
                                          responseType: 'text',
                                          transformResponse: [(d) => d],
                                        }).then((r) => r.data),

  // Parsing + AI
  parsed:       (id)                 => client.get(`/resumes/${id}/parsed/`),
  feedback:     (id, targetRole)     => client.post(`/resumes/${id}/feedback/`,
                                                    { target_role: targetRole }),
};
