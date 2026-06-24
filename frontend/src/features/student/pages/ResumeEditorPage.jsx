import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Accordion, Alert, Badge, Button, Card, Col, Form, InputGroup, Row, Spinner,
} from 'react-bootstrap';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { toast } from 'react-toastify';

import { resumesApi } from '@api/resumes.api';

const EMPTY_EXPERIENCE   = { company: '', role: '', start: '', end: '', location: '', bullets: [''] };
const EMPTY_EDUCATION    = { school: '', degree: '', field: '', start: '', end: '', gpa: '', details: '' };
const EMPTY_PROJECT      = { name: '', link: '', description: '' };
const EMPTY_CERT         = { name: '', issuer: '', year: '', url: '' };
const EMPTY_LINK         = { label: '', url: '' };

const DEFAULT_CONTENT = {
  personal:       { full_name:'', email:'', phone:'', location:'', headline:'', links:[] },
  summary:        '',
  experience:     [],
  education:      [],
  skills:         [],
  projects:       [],
  certifications: [],
};

/**
 * Resume editor.
 *
 *   /student/resumes/new           → create a new BUILT resume (?template=MODERN allowed)
 *   /student/resumes/:id/edit      → edit an existing BUILT resume
 *
 * Layout: left = scrollable section editor, right = live preview iframe that
 * re-renders on debounced auto-save.  Saves go via PATCH /resumes/{id}/ for
 * existing, POST /resumes/build/ for new.
 */
export default function ResumeEditorPage() {
  const { id } = useParams();
  const [search] = useSearchParams();
  const nav = useNavigate();

  const isNew = !id;
  const [resume,   setResume]   = useState(null);     // server state (existing only)
  const [content,  setContent]  = useState(DEFAULT_CONTENT);
  const [template, setTemplate] = useState(search.get('template') || 'CLASSIC');
  const [templates,setTpls]     = useState([]);
  const [loading,  setLoading]  = useState(!isNew);
  const [saving,   setSaving]   = useState(false);
  const [previewHtml, setHtml]  = useState('');
  const [previewing,  setPv]    = useState(false);
  const debounceRef = useRef(null);
  const newIdRef    = useRef(null);   // holds the id assigned by POST /build/ on first save

  // ── Initial load ────────────────────────────────────────────
  useEffect(() => {
    resumesApi.templates().then((r) => setTpls(r.data || [])).catch(() => { /* ignore */ });

    if (!isNew) {
      resumesApi.retrieve(id)
        .then((res) => {
          setResume(res.data);
          setContent({ ...DEFAULT_CONTENT, ...(res.data.content || {}) });
          setTemplate(res.data.template || 'CLASSIC');
        })
        .catch((err) => toast.error(err.response?.data?.error?.message || 'Load failed'))
        .finally(() => setLoading(false));
    }
  }, [id, isNew]);

  // ── Re-render preview whenever content/template changes (debounced) ─
  const refreshPreview = useCallback(async (rid) => {
    if (!rid) return;
    setPv(true);
    try {
      const html = await resumesApi.renderHtml(rid);
      setHtml(html);
    } catch { /* ignore preview errors */ }
    finally { setPv(false); }
  }, []);

  useEffect(() => {
    if (loading) return;
    const rid = id || newIdRef.current;
    if (rid) refreshPreview(rid);
  }, [id, loading, content, template, refreshPreview]);

  // ── Mutators ────────────────────────────────────────────────
  const setPersonal = (key, val) => setContent((c) => ({ ...c, personal: { ...c.personal, [key]: val } }));
  const setSummary  = (val) => setContent((c) => ({ ...c, summary: val }));

  const addExperience = () => setContent((c) => ({ ...c, experience: [...c.experience, { ...EMPTY_EXPERIENCE }] }));
  const setExperience = (i, key, val) => setContent((c) => {
    const xs = [...c.experience]; xs[i] = { ...xs[i], [key]: val }; return { ...c, experience: xs };
  });
  const removeExperience = (i) => setContent((c) => ({ ...c, experience: c.experience.filter((_, idx) => idx !== i) }));
  const setExperienceBullets = (i, bullets) => setContent((c) => {
    const xs = [...c.experience]; xs[i] = { ...xs[i], bullets }; return { ...c, experience: xs };
  });

  const addEducation = () => setContent((c) => ({ ...c, education: [...c.education, { ...EMPTY_EDUCATION }] }));
  const setEducation = (i, key, val) => setContent((c) => {
    const xs = [...c.education]; xs[i] = { ...xs[i], [key]: val }; return { ...c, education: xs };
  });
  const removeEducation = (i) => setContent((c) => ({ ...c, education: c.education.filter((_, idx) => idx !== i) }));

  const addProject = () => setContent((c) => ({ ...c, projects: [...c.projects, { ...EMPTY_PROJECT }] }));
  const setProject = (i, key, val) => setContent((c) => {
    const xs = [...c.projects]; xs[i] = { ...xs[i], [key]: val }; return { ...c, projects: xs };
  });
  const removeProject = (i) => setContent((c) => ({ ...c, projects: c.projects.filter((_, idx) => idx !== i) }));

  const addCert = () => setContent((c) => ({ ...c, certifications: [...c.certifications, { ...EMPTY_CERT }] }));
  const setCert = (i, key, val) => setContent((c) => {
    const xs = [...c.certifications]; xs[i] = { ...xs[i], [key]: val }; return { ...c, certifications: xs };
  });
  const removeCert = (i) => setContent((c) => ({ ...c, certifications: c.certifications.filter((_, idx) => idx !== i) }));

  const setSkill = (idx, val) => setContent((c) => {
    const xs = [...c.skills]; xs[idx] = val; return { ...c, skills: xs };
  });
  const addSkill    = () => setContent((c) => ({ ...c, skills: [...c.skills, ''] }));
  const removeSkill = (idx) => setContent((c) => ({ ...c, skills: c.skills.filter((_, i) => i !== idx) }));

  const addLink = () => setPersonal('links', [...(content.personal.links || []), { ...EMPTY_LINK }]);
  const setLink = (i, key, val) => {
    const links = [...(content.personal.links || [])];
    links[i] = { ...links[i], [key]: val };
    setPersonal('links', links);
  };
  const removeLink = (i) => setPersonal('links', (content.personal.links || []).filter((_, idx) => idx !== i));

  // ── Save (manual + debounced auto-save) ────────────────────
  const save = useCallback(async ({ silent = false } = {}) => {
    setSaving(true);
    try {
      // Strip empty bullets/skills before sending
      const clean = {
        ...content,
        skills: content.skills.filter((s) => s.trim()),
        experience: content.experience.map((x) => ({
          ...x, bullets: (x.bullets || []).filter((b) => b.trim()),
        })),
      };

      if (isNew && !newIdRef.current) {
        const res = await resumesApi.build({ template, content: clean });
        newIdRef.current = res.data.id;
        setResume(res.data);
        if (!silent) toast.success('Résumé created.');
        // Replace URL so subsequent saves are PATCHes
        nav(`/student/resumes/${res.data.id}/edit`, { replace: true });
      } else {
        const rid = id || newIdRef.current;
        const res = await resumesApi.update(rid, { template, content: clean });
        setResume(res.data);
        if (!silent) toast.success('Saved.');
      }
    } catch (err) {
      toast.error(err.response?.data?.error?.message || 'Save failed.');
    } finally {
      setSaving(false);
    }
  }, [content, template, id, isNew, nav]);

  // Debounced auto-save when content/template changes (only for existing)
  useEffect(() => {
    if (loading || isNew && !newIdRef.current) return;
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => save({ silent: true }), 1500);
    return () => clearTimeout(debounceRef.current);
    /* eslint-disable-next-line react-hooks/exhaustive-deps */
  }, [content, template]);

  if (loading) return <div className="text-center p-5"><Spinner /></div>;

  const rid = id || newIdRef.current;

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
    setTimeout(() => { try { win.focus(); win.print(); } catch (_) {} }, 300);
  };

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-3">
        <div>
          <Button variant="link" className="p-0 text-decoration-none" onClick={() => nav('/student/resumes')}>
            &larr; Back to résumés
          </Button>
          <h2 className="mb-0 mt-1">{isNew ? 'New résumé' : 'Edit résumé'}</h2>
          {saving && <small className="text-muted"><Spinner size="sm" /> saving…</small>}
        </div>
        <div className="d-flex gap-2 align-items-center">
          <Form.Select size="sm" value={template} onChange={(e) => setTemplate(e.target.value)}
                       style={{ width: 180 }}>
            {templates.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
          </Form.Select>
          <Button variant="success" onClick={() => save()} disabled={saving}>
            <i className="bi bi-cloud-arrow-up me-1" />Save now
          </Button>
          {rid && (
            <Button variant="outline-secondary" onClick={openPrint}>
              <i className="bi bi-printer me-1" />Print
            </Button>
          )}
        </div>
      </div>

      <Row className="g-3">
        {/* ── Editor pane ───────────────────────────────────── */}
        <Col lg={6}>
          <Accordion defaultActiveKey={['0','1']} alwaysOpen>
            {/* PERSONAL */}
            <Accordion.Item eventKey="0">
              <Accordion.Header><strong>Personal</strong></Accordion.Header>
              <Accordion.Body>
                <Row className="g-2">
                  <Col md={6}><Form.Label className="small mb-1">Full name</Form.Label>
                    <Form.Control value={content.personal.full_name}
                      onChange={(e) => setPersonal('full_name', e.target.value)} /></Col>
                  <Col md={6}><Form.Label className="small mb-1">Headline</Form.Label>
                    <Form.Control value={content.personal.headline}
                      placeholder="e.g. Senior Backend Engineer"
                      onChange={(e) => setPersonal('headline', e.target.value)} /></Col>
                  <Col md={6}><Form.Label className="small mb-1">Email</Form.Label>
                    <Form.Control type="email" value={content.personal.email}
                      onChange={(e) => setPersonal('email', e.target.value)} /></Col>
                  <Col md={6}><Form.Label className="small mb-1">Phone</Form.Label>
                    <Form.Control value={content.personal.phone}
                      onChange={(e) => setPersonal('phone', e.target.value)} /></Col>
                  <Col md={12}><Form.Label className="small mb-1">Location</Form.Label>
                    <Form.Control value={content.personal.location}
                      placeholder="City, Country" onChange={(e) => setPersonal('location', e.target.value)} /></Col>
                </Row>
                <Form.Label className="small mt-3 mb-1 d-block">Links</Form.Label>
                {(content.personal.links || []).map((l, i) => (
                  <InputGroup key={i} className="mb-1">
                    <Form.Control placeholder="Label" value={l.label}
                      onChange={(e) => setLink(i, 'label', e.target.value)} style={{ maxWidth: 140 }} />
                    <Form.Control placeholder="https://…" value={l.url}
                      onChange={(e) => setLink(i, 'url', e.target.value)} />
                    <Button variant="outline-danger" onClick={() => removeLink(i)}>&times;</Button>
                  </InputGroup>
                ))}
                <Button size="sm" variant="outline-primary" onClick={addLink}>+ Add link</Button>
              </Accordion.Body>
            </Accordion.Item>

            {/* SUMMARY */}
            <Accordion.Item eventKey="1">
              <Accordion.Header><strong>Summary</strong></Accordion.Header>
              <Accordion.Body>
                <Form.Control as="textarea" rows={4} value={content.summary}
                  placeholder="2–4 lines about you, your strengths, and what you're after."
                  onChange={(e) => setSummary(e.target.value)} />
              </Accordion.Body>
            </Accordion.Item>

            {/* EXPERIENCE */}
            <Accordion.Item eventKey="2">
              <Accordion.Header><strong>Experience</strong> <Badge bg="secondary" className="ms-2">{content.experience.length}</Badge></Accordion.Header>
              <Accordion.Body>
                {content.experience.map((x, i) => (
                  <Card key={i} className="mb-2 border">
                    <Card.Body>
                      <Row className="g-2">
                        <Col md={6}><Form.Control placeholder="Role" value={x.role}
                          onChange={(e) => setExperience(i, 'role', e.target.value)} /></Col>
                        <Col md={6}><Form.Control placeholder="Company" value={x.company}
                          onChange={(e) => setExperience(i, 'company', e.target.value)} /></Col>
                        <Col md={4}><Form.Control placeholder="Start (e.g. Jan 2022)" value={x.start}
                          onChange={(e) => setExperience(i, 'start', e.target.value)} /></Col>
                        <Col md={4}><Form.Control placeholder="End (or Present)" value={x.end}
                          onChange={(e) => setExperience(i, 'end', e.target.value)} /></Col>
                        <Col md={4}><Form.Control placeholder="Location" value={x.location}
                          onChange={(e) => setExperience(i, 'location', e.target.value)} /></Col>
                      </Row>
                      <Form.Label className="small mt-3 mb-1">Bullets</Form.Label>
                      {(x.bullets || []).map((b, bi) => (
                        <InputGroup key={bi} className="mb-1">
                          <Form.Control value={b}
                            placeholder="Built X that improved Y by Z%"
                            onChange={(e) => {
                              const bs = [...(x.bullets || [])];
                              bs[bi] = e.target.value;
                              setExperienceBullets(i, bs);
                            }} />
                          <Button variant="outline-danger" onClick={() => {
                            const bs = (x.bullets || []).filter((_, k) => k !== bi);
                            setExperienceBullets(i, bs.length ? bs : ['']);
                          }}>&times;</Button>
                        </InputGroup>
                      ))}
                      <Button size="sm" variant="outline-primary"
                        onClick={() => setExperienceBullets(i, [...(x.bullets || []), ''])}>
                        + Bullet
                      </Button>
                      <Button size="sm" variant="outline-danger" className="ms-2"
                        onClick={() => removeExperience(i)}>Remove role</Button>
                    </Card.Body>
                  </Card>
                ))}
                <Button variant="primary" onClick={addExperience}>+ Add experience</Button>
              </Accordion.Body>
            </Accordion.Item>

            {/* EDUCATION */}
            <Accordion.Item eventKey="3">
              <Accordion.Header><strong>Education</strong> <Badge bg="secondary" className="ms-2">{content.education.length}</Badge></Accordion.Header>
              <Accordion.Body>
                {content.education.map((e, i) => (
                  <Card key={i} className="mb-2 border">
                    <Card.Body>
                      <Row className="g-2">
                        <Col md={8}><Form.Control placeholder="School" value={e.school}
                          onChange={(ev) => setEducation(i, 'school', ev.target.value)} /></Col>
                        <Col md={4}><Form.Control placeholder="GPA" value={e.gpa}
                          onChange={(ev) => setEducation(i, 'gpa', ev.target.value)} /></Col>
                        <Col md={6}><Form.Control placeholder="Degree (e.g. B.Tech)" value={e.degree}
                          onChange={(ev) => setEducation(i, 'degree', ev.target.value)} /></Col>
                        <Col md={6}><Form.Control placeholder="Field of study" value={e.field}
                          onChange={(ev) => setEducation(i, 'field', ev.target.value)} /></Col>
                        <Col md={6}><Form.Control placeholder="Start" value={e.start}
                          onChange={(ev) => setEducation(i, 'start', ev.target.value)} /></Col>
                        <Col md={6}><Form.Control placeholder="End" value={e.end}
                          onChange={(ev) => setEducation(i, 'end', ev.target.value)} /></Col>
                        <Col md={12}><Form.Control as="textarea" rows={2} placeholder="Honours, coursework, etc."
                          value={e.details} onChange={(ev) => setEducation(i, 'details', ev.target.value)} /></Col>
                      </Row>
                      <Button size="sm" variant="outline-danger" className="mt-2"
                        onClick={() => removeEducation(i)}>Remove</Button>
                    </Card.Body>
                  </Card>
                ))}
                <Button variant="primary" onClick={addEducation}>+ Add education</Button>
              </Accordion.Body>
            </Accordion.Item>

            {/* SKILLS */}
            <Accordion.Item eventKey="4">
              <Accordion.Header><strong>Skills</strong> <Badge bg="secondary" className="ms-2">{content.skills.length}</Badge></Accordion.Header>
              <Accordion.Body>
                {content.skills.map((s, i) => (
                  <InputGroup key={i} className="mb-1">
                    <Form.Control value={s}
                      placeholder="e.g. Python"
                      onChange={(e) => setSkill(i, e.target.value)} />
                    <Button variant="outline-danger" onClick={() => removeSkill(i)}>&times;</Button>
                  </InputGroup>
                ))}
                <Button variant="primary" onClick={addSkill}>+ Add skill</Button>
              </Accordion.Body>
            </Accordion.Item>

            {/* PROJECTS */}
            <Accordion.Item eventKey="5">
              <Accordion.Header><strong>Projects</strong> <Badge bg="secondary" className="ms-2">{content.projects.length}</Badge></Accordion.Header>
              <Accordion.Body>
                {content.projects.map((p, i) => (
                  <Card key={i} className="mb-2 border">
                    <Card.Body>
                      <Row className="g-2">
                        <Col md={6}><Form.Control placeholder="Name" value={p.name}
                          onChange={(e) => setProject(i, 'name', e.target.value)} /></Col>
                        <Col md={6}><Form.Control placeholder="Link" value={p.link}
                          onChange={(e) => setProject(i, 'link', e.target.value)} /></Col>
                        <Col md={12}><Form.Control as="textarea" rows={2} placeholder="Description"
                          value={p.description} onChange={(e) => setProject(i, 'description', e.target.value)} /></Col>
                      </Row>
                      <Button size="sm" variant="outline-danger" className="mt-2"
                        onClick={() => removeProject(i)}>Remove</Button>
                    </Card.Body>
                  </Card>
                ))}
                <Button variant="primary" onClick={addProject}>+ Add project</Button>
              </Accordion.Body>
            </Accordion.Item>

            {/* CERTIFICATIONS */}
            <Accordion.Item eventKey="6">
              <Accordion.Header><strong>Certifications</strong> <Badge bg="secondary" className="ms-2">{content.certifications.length}</Badge></Accordion.Header>
              <Accordion.Body>
                {content.certifications.map((c, i) => (
                  <Card key={i} className="mb-2 border">
                    <Card.Body>
                      <Row className="g-2">
                        <Col md={6}><Form.Control placeholder="Name" value={c.name}
                          onChange={(e) => setCert(i, 'name', e.target.value)} /></Col>
                        <Col md={3}><Form.Control placeholder="Year" value={c.year}
                          onChange={(e) => setCert(i, 'year', e.target.value)} /></Col>
                        <Col md={3}><Form.Control placeholder="Issuer" value={c.issuer}
                          onChange={(e) => setCert(i, 'issuer', e.target.value)} /></Col>
                      </Row>
                      <Button size="sm" variant="outline-danger" className="mt-2"
                        onClick={() => removeCert(i)}>Remove</Button>
                    </Card.Body>
                  </Card>
                ))}
                <Button variant="primary" onClick={addCert}>+ Add certification</Button>
              </Accordion.Body>
            </Accordion.Item>
          </Accordion>
        </Col>

        {/* ── Live preview ──────────────────────────────────── */}
        <Col lg={6}>
          <Card className="shadow-sm sticky-top" style={{ top: 20 }}>
            <Card.Header className="d-flex justify-content-between align-items-center">
              <strong>Live preview</strong>
              {previewing && <Spinner size="sm" />}
            </Card.Header>
            <Card.Body className="p-0">
              {!rid ? (
                <Alert variant="info" className="m-3 mb-0">
                  Click <strong>Save now</strong> once to create the résumé, then the preview will update automatically as you type.
                </Alert>
              ) : previewHtml ? (
                <iframe title="Preview" srcDoc={previewHtml}
                  style={{ width: '100%', height: 880, border: 0 }} />
              ) : <div className="text-center p-5"><Spinner /></div>}
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </div>
  );
}
