import client from './client';

export const studentsApi = {
  me:              ()           => client.get('/students/me/'),
  updateMe:        (payload)    => client.patch('/students/me/', payload),
  dashboard:       ()           => client.get('/students/me/dashboard/'),
  analytics:       ()           => client.get('/analytics/student/'),
  recommendations: ()           => client.get('/students/me/recommendations/'),

  uploadAvatar:    (file)       => {
    const fd = new FormData();
    fd.append('avatar', file);
    return client.post('/students/me/avatar/', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  removeAvatar:    ()           => client.delete('/students/me/avatar/'),

  educations: {
    list:   ()                  => client.get('/students/me/educations/'),
    create: (payload)           => client.post('/students/me/educations/', payload),
    update: (id, payload)       => client.patch(`/students/me/educations/${id}/`, payload),
    remove: (id)                => client.delete(`/students/me/educations/${id}/`),
  },
  experiences: {
    list:   ()                  => client.get('/students/me/experiences/'),
    create: (payload)           => client.post('/students/me/experiences/', payload),
    update: (id, payload)       => client.patch(`/students/me/experiences/${id}/`, payload),
    remove: (id)                => client.delete(`/students/me/experiences/${id}/`),
  },
  projects: {
    list:   ()                  => client.get('/students/me/projects/'),
    create: (payload)           => client.post('/students/me/projects/', payload),
    update: (id, payload)       => client.patch(`/students/me/projects/${id}/`, payload),
    remove: (id)                => client.delete(`/students/me/projects/${id}/`),
  },
  certifications: {
    list:   ()                  => client.get('/students/me/certifications/'),
    create: (payload)           => client.post('/students/me/certifications/', payload),
    update: (id, payload)       => client.patch(`/students/me/certifications/${id}/`, payload),
    remove: (id)                => client.delete(`/students/me/certifications/${id}/`),
  },
  skills: {
    create: (payload)           => client.post('/students/me/skills/', payload),
    update: (id, payload)       => client.patch(`/students/me/skills/${id}/`, payload),
    remove: (id)                => client.delete(`/students/me/skills/${id}/`),
  },
};
