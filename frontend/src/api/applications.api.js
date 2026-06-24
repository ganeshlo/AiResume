import client from './client';

export const applicationsApi = {
  list:           (params)              => client.get('/applications/', { params }),
  retrieve:       (id)                  => client.get(`/applications/${id}/`),
  create:         (payload)             => client.post('/applications/', payload),
  withdraw:       (id)                  => client.post(`/applications/${id}/withdraw/`),
  changeStatus:   (id, toStatus, note)  => client.patch(`/applications/${id}/status/`,
                                            { to_status: toStatus, note }),
  history:        (id)                  => client.get(`/applications/${id}/history/`),

  interviews: {
    list:     (appId)          => client.get(`/applications/${appId}/interviews/`),
    schedule: (appId, payload) => client.post(`/applications/${appId}/interviews/`, payload),
    upcoming: ()               => client.get('/applications/interviews/upcoming/'),
  },
};
