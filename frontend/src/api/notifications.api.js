import client from './client';

export const notificationsApi = {
  list:        (params)   => client.get('/notifications/', { params }),
  unreadCount: ()         => client.get('/notifications/', { params: { unread: 'true' } })
                              .then((res) => {
                                const xs = res.data.results || res.data;
                                return xs.filter((n) => !n.read_at).length;
                              }),
  markRead:    (id)       => client.post(`/notifications/${id}/mark-read/`),
  markAllRead: ()         => client.post('/notifications/mark-all-read/'),
  preferences: {
    get:    () => client.get('/notifications/preferences/'),
    update: (payload) => client.patch('/notifications/preferences/', payload),
  },
};
