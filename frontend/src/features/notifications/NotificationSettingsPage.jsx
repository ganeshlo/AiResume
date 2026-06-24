import { useEffect, useState } from 'react';
import { Alert, Card, Form, Spinner } from 'react-bootstrap';
import { toast } from 'react-toastify';

import { notificationsApi } from '@api/notifications.api';

/**
 * Shared notification-preferences screen (student + recruiter).
 * Master channel toggles + per-category opt-outs. Saves automatically.
 */
export default function NotificationSettingsPage() {
  const [prefs, setPrefs]   = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    notificationsApi.preferences.get()
      .then((r) => setPrefs(r.data))
      .catch(() => setPrefs({
        available_categories: [], muted_categories: [],
        in_app_enabled: true, email_enabled: true,
      }));
  }, []);

  const save = async (patch) => {
    const prev = prefs;
    setPrefs((p) => ({ ...p, ...patch }));   // optimistic
    setSaving(true);
    try {
      const { data } = await notificationsApi.preferences.update(patch);
      setPrefs(data);
    } catch {
      setPrefs(prev);
      toast.error('Could not save preferences');
    } finally {
      setSaving(false);
    }
  };

  const toggleMaster = (key) => (e) => save({ [key]: e.target.checked });

  const toggleCategory = (catKey) => (e) => {
    const muted = new Set(prefs.muted_categories || []);
    if (e.target.checked) muted.delete(catKey); else muted.add(catKey); // checked = "receive"
    save({ muted_categories: [...muted] });
  };

  if (!prefs) return <div className="text-center p-5"><Spinner /></div>;

  const muted = new Set(prefs.muted_categories || []);
  const cats  = prefs.available_categories || [];

  return (
    <>
      <h2 className="mb-1">Notification settings</h2>
      <p className="text-muted">Choose how and what SmartHire notifies you about. Changes save automatically.</p>

      <Card className="shadow-sm mb-4" style={{ maxWidth: 720 }}>
        <Card.Header className="bg-white fw-semibold">Channels</Card.Header>
        <Card.Body>
          <Form.Check
            type="switch" id="ch-inapp"
            label="In-app notifications (the bell)"
            checked={!!prefs.in_app_enabled}
            onChange={toggleMaster('in_app_enabled')}
            disabled={saving}
          />
          <Form.Text className="text-muted d-block mb-3">
            When off, you won&rsquo;t receive any in-app notifications.
          </Form.Text>
          <Form.Check
            type="switch" id="ch-email"
            label="Email notifications"
            checked={!!prefs.email_enabled}
            onChange={toggleMaster('email_enabled')}
            disabled={saving}
          />
        </Card.Body>
      </Card>

      <Card className="shadow-sm" style={{ maxWidth: 720 }}>
        <Card.Header className="bg-white fw-semibold">Categories</Card.Header>
        <Card.Body>
          {cats.length === 0 ? (
            <div className="text-muted small">No categories available.</div>
          ) : cats.map((c) => (
            <div key={c.key} className="d-flex justify-content-between align-items-start py-2 border-bottom">
              <div className="pe-3">
                <div className="fw-semibold">{c.label}</div>
                <div className="text-muted small">{c.description}</div>
              </div>
              <Form.Check
                type="switch" id={`cat-${c.key}`}
                checked={!muted.has(c.key)}
                onChange={toggleCategory(c.key)}
                disabled={saving || !prefs.in_app_enabled}
              />
            </div>
          ))}
          {!prefs.in_app_enabled && (
            <Alert variant="light" className="border mt-3 mb-0 small">
              Turn on in-app notifications to manage individual categories.
            </Alert>
          )}
        </Card.Body>
      </Card>
    </>
  );
}
