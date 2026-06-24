import { useEffect, useMemo, useState } from 'react';
import { Alert, Badge, Button, ButtonGroup, Card, Spinner } from 'react-bootstrap';
import { useNavigate, useParams } from 'react-router-dom';
import { toast } from 'react-toastify';

import { resumesApi } from '@api/resumes.api';
import ResumeFeedbackPanel from '@components/ResumeFeedbackPanel.jsx';

/**
 * Resume detail / preview page.
 *
 *  BUILT  uploads → embed the rendered HTML (via authenticated fetch + srcDoc).
 *  UPLOAD uploads → embed the underlying PDF via download_url.
 *
 * Sidebar shows metadata, AI feedback button, and quick actions
 * (set-default, delete, edit-in-builder, change-template).
 */
export default function ResumeDetailPage() {
  const { id } = useParams();
  const nav    = useNavigate();

  const [resume,  setResume]    = useState(null);
  const [previewHtml, setHtml]  = useState('');
  const [loading, setLoading]   = useState(true);
  const [error,   setError]     = useState(null);
  const [templates, setTemplates] = useState([]);
  const [feedback, setFeedback] = useState(null);
  const [fbLoading, setFbLoad]  = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const [r, t] = await Promise.all([
        resumesApi.retrieve(id),
        resumesApi.templates().catch(() => ({ data: [] })),
      ]);
      setResume(r.data);
      setTemplates(t.data || []);

      // Preview: HTML for BUILT, embedded PDF for UPLOADED
      if (r.data.source === 'BUILT') {
        const html = await resumesApi.renderHtml(id);
        setHtml(html);
      }
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Could not load résumé.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [id]);

  const changeTemplate = async (tplId) => {
    try {
      const res = await resumesApi.update(id, { template: tplId });
      setResume(res.data);
      // Refresh the preview HTML
      const html = await resumesApi.renderHtml(id);
      setHtml(html);
      toast.success(`Template changed to ${tplId}.`);
    } catch (err) {
      toast.error(err.response?.data?.error?.message || 'Could not change template.');
    }
  };

  const setDefault = async () => {
    try { await resumesApi.setPrimary(id); toast.success('Default updated.'); load(); }
    catch (err) { toast.error(err.response?.data?.error?.message || 'Failed.'); }
  };

  const remove = async () => {
    if (!window.confirm('Delete this résumé?')) return;
    try { await resumesApi.remove(id); toast.success('Deleted.'); nav('/student/resumes'); }
    catch (err) { toast.error(err.response?.data?.error?.message || 'Failed.'); }
  };

  const runFeedback = async () => {
    setFbLoad(true);
    try {
      const res = await resumesApi.feedback(id, null);
      setFeedback(res.data);
    } catch (err) {
      toast.error(err.response?.data?.error?.message || 'AI feedback failed.');
    } finally {
      setFbLoad(false);
    }
  };

  const openPrint = () => {
    if (!previewHtml) {
      toast.warn('Preview is still loading.');
      return;
    }
    const win = window.open('', '_blank');
    if (!win) {
      toast.error('Pop-up blocked. Allow pop-ups to print.');
      return;
    }
    win.document.open();
    win.document.write(previewHtml);
    win.document.close();
    // Give the browser a tick to render before invoking print
    setTimeout(() => { try { win.focus(); win.print(); } catch (_) {} }, 300);
  };

  const isBuilt = resume?.source === 'BUILT';

  if (loading)        return <div className="text-center p-5"><Spinner /></div>;
  if (error)          return <Alert variant="warning">{error}</Alert>;
  if (!resume)        return null;

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-3">
        <div>
          <Button variant="link" className="p-0 text-decoration-none" onClick={() => nav('/student/resumes')}>
            &larr; Back to résumés
          </Button>
          <h2 className="mb-0 mt-1">
            {resume.original_filename || resume.file_name}
            {resume.is_default && <Badge bg="success" className="ms-2">Default</Badge>}
            <Badge bg="secondary" className="ms-2">{resume.source}</Badge>
          </h2>
          <div className="text-muted small">
            v{resume.version} · {new Date(resume.created_at).toLocaleString()} · {resume.status}
          </div>
        </div>
        <ButtonGroup>
          {!resume.is_default && (
            <Button variant="outline-success" onClick={setDefault}>Set as default</Button>
          )}
          {isBuilt && (
            <Button variant="primary" onClick={() => nav(`/student/resumes/${id}/edit`)}>
              <i className="bi bi-pencil-square me-1" />Edit
            </Button>
          )}
          {isBuilt && (
            <Button variant="outline-secondary" onClick={openPrint}>
              <i className="bi bi-printer me-1" />Print / PDF
            </Button>
          )}
          <Button variant="outline-danger" onClick={remove}>Delete</Button>
        </ButtonGroup>
      </div>

      <div className="row g-3">
        {/* ── Preview pane ─────────────────────────────────── */}
        <div className="col-lg-8">
          <Card className="shadow-sm">
            <Card.Body className="p-0" style={{ minHeight: 700 }}>
              {isBuilt ? (
                previewHtml ? (
                  <iframe
                    title="Resume preview"
                    srcDoc={previewHtml}
                    style={{ width: '100%', height: 900, border: 0 }}
                  />
                ) : <div className="text-center p-5"><Spinner /></div>
              ) : resume.download_url ? (
                <iframe
                  title="Resume PDF"
                  src={resume.download_url + '#view=FitH'}
                  style={{ width: '100%', height: 900, border: 0 }}
                />
              ) : (
                <Alert variant="warning" className="m-3">
                  This résumé has no file attached.
                </Alert>
              )}
            </Card.Body>
          </Card>
        </div>

        {/* ── Sidebar ──────────────────────────────────────── */}
        <div className="col-lg-4">
          {isBuilt && templates.length > 0 && (
            <Card className="shadow-sm mb-3">
              <Card.Header><strong>Template</strong></Card.Header>
              <Card.Body className="d-grid gap-2">
                {templates.map((t) => (
                  <Button key={t.id}
                    variant={resume.template === t.id ? 'primary' : 'outline-primary'}
                    onClick={() => changeTemplate(t.id)}
                    className="text-start">
                    <div className="d-flex justify-content-between align-items-center">
                      <strong>{t.name}</strong>
                      <span style={{ display:'inline-block', width: 14, height: 14, borderRadius: '50%',
                                     background: t.accent }} />
                    </div>
                    <div className="small text-muted">{t.description}</div>
                  </Button>
                ))}
              </Card.Body>
            </Card>
          )}

          <Card className="shadow-sm mb-3">
            <Card.Header><strong>AI feedback</strong></Card.Header>
            <Card.Body>
              <Button variant="outline-primary" size="sm" onClick={runFeedback} disabled={fbLoading}>
                {fbLoading
                  ? <><Spinner size="sm" className="me-1" />Analyzing…</>
                  : <><i className="bi bi-magic me-1" />Get AI feedback</>}
              </Button>
              {feedback && <ResumeFeedbackPanel feedback={feedback} />}
            </Card.Body>
          </Card>

          {isBuilt && resume.content?.skills?.length > 0 && (
            <Card className="shadow-sm">
              <Card.Header><strong>Skills</strong></Card.Header>
              <Card.Body className="d-flex flex-wrap gap-1">
                {resume.content.skills.map((s) =>
                  <Badge key={s} bg="light" text="dark" className="border">{s}</Badge>
                )}
              </Card.Body>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
