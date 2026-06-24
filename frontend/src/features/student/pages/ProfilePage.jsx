import { useEffect, useState } from 'react';
import { Alert, Badge, Col, Row, Spinner } from 'react-bootstrap';

import { studentsApi } from '@api/students.api';
import ProfileHeader from '../components/ProfileHeader.jsx';
import SkillsSection from '../components/SkillsSection.jsx';
import CrudSection from '../components/CrudSection.jsx';

const EMPLOYMENT_TYPES = ['', 'Full-time', 'Part-time', 'Internship', 'Contract', 'Freelance']
  .map((v) => ({ value: v, label: v || '—' }));

// ── Field schemas ────────────────────────────────────────────────
const EXPERIENCE_FIELDS = [
  { name: 'title',        label: 'Job title',  type: 'text', required: true, col: 6 },
  { name: 'company_name', label: 'Company',    type: 'text', required: true, col: 6 },
  { name: 'employment_type', label: 'Employment type', type: 'select', options: EMPLOYMENT_TYPES, col: 6 },
  { name: 'location',     label: 'Location',   type: 'text', col: 6 },
  { name: 'start_date',   label: 'Start date', type: 'date', required: true, col: 6 },
  { name: 'end_date',     label: 'End date',   type: 'date', col: 6, help: 'Leave empty if current' },
  { name: 'is_current',   label: 'I currently work here', type: 'checkbox', col: 12 },
  { name: 'description',  label: 'Description', type: 'textarea', rows: 3, col: 12 },
];

const EDUCATION_FIELDS = [
  { name: 'degree',         label: 'Degree',       type: 'text', required: true, col: 6 },
  { name: 'institution',    label: 'Institution',  type: 'text', required: true, col: 6 },
  { name: 'field_of_study', label: 'Field of study', type: 'text', col: 6 },
  { name: 'grade',          label: 'Grade / GPA',  type: 'text', col: 6 },
  { name: 'start_date',     label: 'Start date',   type: 'date', col: 6 },
  { name: 'end_date',       label: 'End date',     type: 'date', col: 6 },
  { name: 'is_current',     label: 'I currently study here', type: 'checkbox', col: 12 },
  { name: 'description',    label: 'Description',   type: 'textarea', rows: 2, col: 12 },
];

const PROJECT_FIELDS = [
  { name: 'title',       label: 'Project title', type: 'text', required: true, col: 12 },
  { name: 'description', label: 'Description',    type: 'textarea', rows: 3, col: 12 },
  { name: 'tech_stack',  label: 'Tech stack',     type: 'tags', col: 12,
    help: 'Comma-separated, e.g. React, Node, PostgreSQL' },
  { name: 'url',         label: 'Project URL',    type: 'url', col: 12 },
  { name: 'start_date',  label: 'Start date',     type: 'date', col: 6 },
  { name: 'end_date',    label: 'End date',       type: 'date', col: 6 },
];

const CERT_FIELDS = [
  { name: 'name',           label: 'Certification', type: 'text', required: true, col: 12 },
  { name: 'issuer',         label: 'Issuer',        type: 'text', col: 6 },
  { name: 'issued_on',      label: 'Issued on',     type: 'date', col: 6 },
  { name: 'expires_on',     label: 'Expires on',    type: 'date', col: 6 },
  { name: 'credential_url', label: 'Credential URL', type: 'url', col: 6 },
];

// ── Helpers ──────────────────────────────────────────────────────
const fmt = (d) => (d ? new Date(d).toLocaleDateString(undefined, { month: 'short', year: 'numeric' }) : '');
const range = (start, end, current) =>
  [fmt(start), current ? 'Present' : fmt(end)].filter(Boolean).join(' – ');

export default function ProfilePage() {
  const [profile, setProfile] = useState(null);
  const [error, setError]     = useState(null);

  const load = () => studentsApi.me()
    .then((res) => setProfile(res.data))
    .catch((err) => setError(err.response?.data?.error?.message || 'Failed to load profile.'));

  useEffect(() => { load(); }, []);

  if (error)    return <Alert variant="warning">{error}</Alert>;
  if (!profile) return <div className="text-center p-5"><Spinner /></div>;

  return (
    <div className="w-100">
      <Row className="g-4">
        {/* Sticky profile card */}
        <Col xs={12} lg={4}>
          <div style={{ position: 'sticky', top: '1rem' }}>
            <ProfileHeader profile={profile} onChanged={load} />
          </div>
        </Col>

        {/* Scrolling sections */}
        <Col xs={12} lg={8}>
          <SkillsSection skills={profile.skills} onChanged={load} />

          <CrudSection
            title="Experience" icon="bi-briefcase" addLabel="Add experience"
            items={profile.experiences} fields={EXPERIENCE_FIELDS}
            api={studentsApi.experiences} onChanged={load}
            emptyText="Add your work history to strengthen your profile."
            renderItem={(x) => (
              <>
                <div className="fw-semibold">{x.title}</div>
                <div className="text-muted small">
                  {x.company_name}{x.employment_type ? ` · ${x.employment_type}` : ''}
                  {x.location ? ` · ${x.location}` : ''}
                </div>
                <div className="text-muted small">{range(x.start_date, x.end_date, x.is_current)}</div>
                {x.description && <div className="small mt-1" style={{ whiteSpace: 'pre-wrap' }}>{x.description}</div>}
              </>
            )}
          />

          <CrudSection
            title="Education" icon="bi-mortarboard" addLabel="Add education"
            items={profile.educations} fields={EDUCATION_FIELDS}
            api={studentsApi.educations} onChanged={load}
            emptyText="Add your degrees and schools."
            renderItem={(e) => (
              <>
                <div className="fw-semibold">{e.degree}{e.field_of_study ? `, ${e.field_of_study}` : ''}</div>
                <div className="text-muted small">{e.institution}</div>
                <div className="text-muted small">
                  {range(e.start_date, e.end_date, e.is_current)}
                  {e.grade ? ` · ${e.grade}` : ''}
                </div>
                {e.description && <div className="small mt-1">{e.description}</div>}
              </>
            )}
          />

          <CrudSection
            title="Projects" icon="bi-kanban" addLabel="Add project"
            items={profile.projects} fields={PROJECT_FIELDS}
            api={studentsApi.projects} onChanged={load}
            emptyText="Showcase projects you've built."
            renderItem={(p) => (
              <>
                <div className="fw-semibold">
                  {p.url ? <a href={p.url} target="_blank" rel="noreferrer">{p.title}</a> : p.title}
                </div>
                {p.description && <div className="small mt-1" style={{ whiteSpace: 'pre-wrap' }}>{p.description}</div>}
                {Array.isArray(p.tech_stack) && p.tech_stack.length > 0 && (
                  <div className="d-flex flex-wrap gap-1 mt-1">
                    {p.tech_stack.map((t) => (
                      <Badge key={t} bg="light" text="dark" className="border">{t}</Badge>
                    ))}
                  </div>
                )}
              </>
            )}
          />

          <CrudSection
            title="Certifications" icon="bi-patch-check" addLabel="Add certification"
            items={profile.certifications} fields={CERT_FIELDS}
            api={studentsApi.certifications} onChanged={load}
            emptyText="List your professional certifications."
            renderItem={(c) => (
              <>
                <div className="fw-semibold">
                  {c.credential_url
                    ? <a href={c.credential_url} target="_blank" rel="noreferrer">{c.name}</a>
                    : c.name}
                </div>
                <div className="text-muted small">
                  {[c.issuer, fmt(c.issued_on)].filter(Boolean).join(' · ')}
                  {c.expires_on ? ` · expires ${fmt(c.expires_on)}` : ''}
                </div>
              </>
            )}
          />
        </Col>
      </Row>
    </div>
  );
}
