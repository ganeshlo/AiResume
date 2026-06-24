import { useEffect, useState } from 'react';
import { Alert, Badge, Button, ButtonGroup, Card, Col, Form, Row, Spinner, Table } from 'react-bootstrap';
import { Link, useNavigate } from 'react-router-dom';
import { toast } from 'react-toastify';

import { resumesApi } from '@api/resumes.api';

const STATUS_VARIANT = {
  PARSED:   'success',
  PARSING:  'info',
  UPLOADED: 'secondary',
  PENDING:  'secondary',
  FAILED:   'danger',
};

const SOURCE_VARIANT = {
  BUILT:    'primary',
  UPLOADED: 'dark',
};

export default function ResumeUploadPage() {
  const nav = useNavigate();
  const [resumes, setResumes] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [file, setFile]       = useState(null);
  const [uploading, setUploading] = useState(false);
  const [loading, setLoading]     = useState(true);

  const refresh = () =>
    resumesApi.list()
      .then((res) => setResumes(res.data.results || res.data))
      .finally(() => setLoading(false));

  useEffect(() => {
    refresh();
    resumesApi.templates().then((r) => setTemplates(r.data || [])).catch(() => {});
  }, []);

  const onUpload = async (e) => {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    const fd = new FormData();
    fd.append('file', file);
    fd.append('is_primary', resumes.length === 0 ? 'true' : 'false');
    try {
      await resumesApi.upload(fd);
      toast.success('Resume uploaded — parsing in background.');
      setFile(null);
      e.target.reset();
      refresh();
    } catch (err) {
      toast.error(err.response?.data?.error?.message
        || err.response?.data?.detail
        || 'Upload failed.');
    } finally {
      setUploading(false);
    }
  };

  const setDefault = async (id) => {
    try {
      await resumesApi.setPrimary(id);
      toast.success('Default résumé updated.');
      refresh();
    } catch (err) {
      toast.error(err.response?.data?.error?.message || 'Could not set default.');
    }
  };

  const remove = async (id) => {
    if (!window.confirm('Delete this résumé?')) return;
    try {
      await resumesApi.remove(id);
      toast.success('Deleted.');
      refresh();
    } catch (err) {
      toast.error(err.response?.data?.error?.message || 'Delete failed.');
    }
  };

  return (
    <>
      <h2 className="mb-4">My résumés</h2>

      {/* ── Template / builder picker ───────────────────────────── */}
      <Card className="shadow-sm mb-4">
        <Card.Header><strong>Build a résumé in the app</strong></Card.Header>
        <Card.Body>
          <p className="text-muted small mb-3">
            Pick a template to start a structured résumé you can edit, preview, print, and reuse for applications.
          </p>
          {templates.length === 0 ? (
            <Spinner size="sm" />
          ) : (
            <Row className="g-3">
              {templates.map((t) => (
                <Col md={4} key={t.id}>
                  <Card className="h-100 border-2"
                    style={{ cursor: 'pointer', borderColor: t.accent }}
                    onClick={() => nav(`/student/resumes/new?template=${t.id}`)}>
                    <Card.Body>
                      <div className="d-flex justify-content-between align-items-center">
                        <strong>{t.name}</strong>
                        <span style={{ display:'inline-block', width: 18, height: 18,
                                       borderRadius: '50%', background: t.accent }} />
                      </div>
                      <div className="small text-muted mt-2">{t.description}</div>
                      <Button size="sm" variant="outline-primary" className="mt-3 w-100">
                        Use this template
                      </Button>
                    </Card.Body>
                  </Card>
                </Col>
              ))}
            </Row>
          )}
        </Card.Body>
      </Card>

      {/* ── Upload existing file ────────────────────────────────── */}
      <Card className="shadow-sm mb-4">
        <Card.Header><strong>…or upload an existing résumé</strong></Card.Header>
        <Card.Body>
          <Form onSubmit={onUpload}>
            <Form.Group className="mb-3">
              <Form.Control type="file" accept=".pdf,.docx"
                onChange={(e) => setFile(e.target.files[0])} required />
              <Form.Text>PDF or DOCX, max 5 MB. AI parsing kicks off automatically.</Form.Text>
            </Form.Group>
            <Button type="submit" disabled={!file || uploading}>
              {uploading ? 'Uploading…' : 'Upload'}
            </Button>
          </Form>
        </Card.Body>
      </Card>

      {/* ── List of all résumés (uploaded + built) ──────────────── */}
      <Card className="shadow-sm">
        <Card.Header>History</Card.Header>
        <Card.Body className="p-0">
          {loading ? (
            <div className="text-center p-4"><Spinner /></div>
          ) : resumes.length === 0 ? (
            <Alert variant="light" className="m-3 mb-0">
              No résumés yet. Pick a template above or upload a file.
            </Alert>
          ) : (
            <Table responsive hover className="mb-0 align-middle">
              <thead>
                <tr>
                  <th>File</th>
                  <th>Type</th>
                  <th>Updated</th>
                  <th>Status</th>
                  <th>Default</th>
                  <th className="text-end pe-3">Actions</th>
                </tr>
              </thead>
              <tbody>
                {resumes.map((r) => (
                  <tr key={r.id} style={{ cursor: 'pointer' }}
                      onClick={() => nav(`/student/resumes/${r.id}`)}>
                    <td>
                      <Link to={`/student/resumes/${r.id}`} onClick={(e) => e.stopPropagation()}>
                        {r.original_filename || r.file_name}
                      </Link>
                      {r.source === 'BUILT' && (
                        <small className="text-muted ms-2">· {r.template}</small>
                      )}
                    </td>
                    <td><Badge bg={SOURCE_VARIANT[r.source] || 'secondary'}>{r.source}</Badge></td>
                    <td>{new Date(r.updated_at || r.created_at).toLocaleString()}</td>
                    <td><Badge bg={STATUS_VARIANT[r.status] || 'secondary'}>{r.status}</Badge></td>
                    <td>{r.is_default ? <Badge bg="success">Default</Badge> : ''}</td>
                    <td className="text-end pe-3" onClick={(e) => e.stopPropagation()}>
                      <ButtonGroup size="sm">
                        {r.source === 'BUILT' && (
                          <Button variant="outline-primary" onClick={() => nav(`/student/resumes/${r.id}/edit`)}>
                            Edit
                          </Button>
                        )}
                        {!r.is_default && (
                          <Button variant="outline-success" onClick={() => setDefault(r.id)}>
                            Default
                          </Button>
                        )}
                        <Button variant="outline-danger" onClick={() => remove(r.id)}>
                          Delete
                        </Button>
                      </ButtonGroup>
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Card.Body>
      </Card>
    </>
  );
}
