import client from './client';

export const adminApi = {
  // Single-call convenience
  overview:          ()        => client.get('/admin/analytics/overview/'),
  analyticsOverview: ()        => client.get('/admin/analytics/overview/'),
  moderationQueue:   ()        => client.get('/admin/moderation/queue/'),
  auditLogs:         (params)  => client.get('/admin/audit-logs/', { params }),

  // Nested grouping (used by Admin pages)
  users: {
    list:   (params)         => client.get('/admin/users/', { params }),
    update: (id, payload)    => client.patch(`/admin/users/${id}/`, payload),
    remove: (id)             => client.delete(`/admin/users/${id}/`),
  },

  companies: {
    list:    (params)        => client.get('/admin/companies/', { params }),
    pending: ()              => client.get('/admin/companies/pending/'),
    verify:  (id)            => client.post(`/admin/companies/${id}/verify/`),
  },

  // Legacy aliases
  pendingCompanies: ()        => client.get('/admin/companies/pending/'),
  verifyCompany:    (id)      => client.post(`/admin/companies/${id}/verify/`),
};
