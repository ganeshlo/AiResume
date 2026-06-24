import client from './client';

/**
 * Saved jobs (bookmarks) + job alerts (saved searches).
 * Backend router mounts these at /api/v1/saved-jobs/ and /api/v1/job-alerts/.
 */
export const alertsApi = {
  saved: {
    // Pass { job_id } or { external_job_id } to check a single item's state.
    list:   (params)      => client.get('/saved-jobs/', { params }),
    create: (payload)     => client.post('/saved-jobs/', payload),
    remove: (id)          => client.delete(`/saved-jobs/${id}/`),
  },
  jobAlerts: {
    list:   ()            => client.get('/job-alerts/'),
    create: (payload)     => client.post('/job-alerts/', payload),
    update: (id, payload) => client.patch(`/job-alerts/${id}/`, payload),
    remove: (id)          => client.delete(`/job-alerts/${id}/`),
  },
};
