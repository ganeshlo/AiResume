import { useEffect, useState } from 'react';
import { Button } from 'react-bootstrap';
import { toast } from 'react-toastify';

import { alertsApi } from '@api/alerts.api';

/**
 * Bookmark toggle for a single job. Pass exactly one of `jobId` (internal) or
 * `externalJobId`. Looks up the existing saved row on mount so the button
 * reflects the current state, then flips create/delete on click.
 */
export default function SaveJobButton({
  jobId,
  externalJobId,
  size,
  variant = 'outline-primary',
  className,
}) {
  const [savedId, setSavedId] = useState(null);
  const [busy, setBusy]   = useState(false);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let active = true;
    const params = jobId ? { job_id: jobId } : { external_job_id: externalJobId };
    alertsApi.saved.list(params)
      .then((r) => {
        if (!active) return;
        const rows = r.data.results || r.data || [];
        setSavedId(rows[0]?.id || null);
      })
      .catch(() => {})
      .finally(() => { if (active) setReady(true); });
    return () => { active = false; };
  }, [jobId, externalJobId]);

  const toggle = async () => {
    setBusy(true);
    try {
      if (savedId) {
        await alertsApi.saved.remove(savedId);
        setSavedId(null);
        toast.info('Removed from saved jobs');
      } else {
        const payload = jobId ? { job_id: jobId } : { external_job_id: externalJobId };
        const r = await alertsApi.saved.create(payload);
        setSavedId(r.data.id);
        toast.success('Saved to your jobs');
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Could not update saved jobs');
    } finally {
      setBusy(false);
    }
  };

  const saved = !!savedId;
  return (
    <Button
      variant={saved ? 'primary' : variant}
      size={size}
      className={className}
      disabled={busy || !ready}
      onClick={toggle}
      title={saved ? 'Remove bookmark' : 'Save this job'}
    >
      <i className={`bi ${saved ? 'bi-bookmark-fill' : 'bi-bookmark'} me-1`} />
      {saved ? 'Saved' : 'Save'}
    </Button>
  );
}
