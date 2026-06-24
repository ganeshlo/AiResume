import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Alert, Badge, Button, Card, Col, Form, InputGroup, Offcanvas,
  Pagination, Row, Spinner, Stack,
} from 'react-bootstrap';
import { toast } from 'react-toastify';

import { externalJobsApi } from '@api/externalJobs.api';

/* ────────────────────────────────────────────────────────────
   Helpers
   ──────────────────────────────────────────────────────────── */

const PAGE_SIZE_OPTIONS = [12, 24, 48, 96];

const EMPLOYMENT_LABELS = {
  FULL_TIME:      'Full-time',
  PART_TIME:      'Part-time',
  CONTRACT:       'Contract',
  INTERNSHIP:     'Internship',
  APPRENTICESHIP: 'Apprenticeship',
  TEMPORARY:      'Temporary',
};

const EXPERIENCE_LABELS = {
  ENTRY:     'Entry',
  JUNIOR:    'Junior',
  MID:       'Mid',
  SENIOR:    'Senior',
  LEAD:      'Lead',
  EXECUTIVE: 'Executive',
};

const COUNTRY_OPTIONS = [
  ['',   'Any country'],
  ['IN', 'India'],
  ['US', 'United States'],
  ['GB', 'United Kingdom'],
  ['CA', 'Canada'],
  ['AU', 'Australia'],
  ['DE', 'Germany'],
  ['SG', 'Singapore'],
];

function timeAgo(iso) {
  const t = Date.parse(iso);
  if (!t) return '';
  const sec = Math.floor((Date.now() - t) / 1000);
  if (sec < 60)        return 'just now';
  if (sec < 3600)      return `${Math.floor(sec / 60)}m ago`;
  if (sec < 86400)     return `${Math.floor(sec / 3600)}h ago`;
  const days = Math.floor(sec / 86400);
  if (days < 7)        return `${days}d ago`;
  if (days < 30)       return `${Math.floor(days / 7)}w ago`;
  return new Date(iso).toLocaleDateString();
}

function fmtSalary(min, max, cur) {
  if (!min && !max) return null;
  const c = cur || '';
  const f = (v) => (typeof v === 'number' ? v.toLocaleString() : v);
  if (min && max)  return `${c} ${f(min)} – ${f(max)}`.trim();
  return `${c} ${f(min || max)}+`.trim();
}

/* ────────────────────────────────────────────────────────────
   Component
   ──────────────────────────────────────────────────────────── */

export default function RecommendationsPage() {
  // ── filters (live) ──
  const [q, setQ]               = useState('software developer');
  const [location, setLocation] = useState('');
  const [country, setCountry]   = useState('');
  const [etype, setEtype]       = useState('');
  const [xlevel, setXlevel]     = useState('');
  const [remoteOnly, setRemote] = useState(false);
  const [officialOnly, setOfficial] = useState(false);
  const [maxDays, setMaxDays]   = useState(15);
  const [pageSize, setPageSize] = useState(12);

  // ── data ──
  const [loading, setLoading] = useState(false);
  const [data, setData]       = useState({ count: 0, sources: {}, results: [], fetched_at: null });
  const [page, setPage]       = useState(0);
  const [selected, setSelected] = useState(null);     // job for offcanvas

  // ── meta (providers + enums, fetched once) ──
  const [meta, setMeta] = useState(null);
  useEffect(() => {
    externalJobsApi.meta()
      .then((r) => setMeta(r.data))
      .catch(() => { /* meta is non-essential */ });
  }, []);

  // ── search ──
  const search = useCallback(async (override = {}) => {
    setLoading(true);
    try {
      const params = {
        q, location, country,
        employment_type: etype, experience_level: xlevel,
        remote_only:   remoteOnly   ? 'true' : undefined,
        official_only: officialOnly ? 'true' : undefined,
        max_days_old: maxDays,
        limit: 1500,
        ...override,
      };
      const { data: res } = await externalJobsApi.search(params);
      setData(res);
      setPage(0);
    } catch (e) {
      toast.error(e?.response?.data?.detail || 'Search failed.');
    } finally {
      setLoading(false);
    }
  }, [q, location, country, etype, xlevel, remoteOnly, officialOnly, maxDays]);

  // initial load
  const didLoad = useRef(false);
  useEffect(() => {
    if (didLoad.current) return;
    didLoad.current = true;
    search();
  }, [search]);

  const submit = (e) => { e?.preventDefault(); search(); };

  const clearAll = () => {
    setLocation(''); setCountry(''); setEtype(''); setXlevel('');
    setRemote(false); setOfficial(false); setMaxDays(15);
    setTimeout(() => search({
      location: '', country: '', employment_type: '', experience_level: '',
      remote_only: undefined, official_only: undefined, max_days_old: 15,
    }), 0);
  };

  const pageCount = Math.max(1, Math.ceil(data.results.length / pageSize));
  const pageItems = useMemo(
    () => data.results.slice(page * pageSize, (page + 1) * pageSize),
    [data.results, page, pageSize],
  );

  return (
    <>
      {/* ── Header ──────────────────────────────────────── */}
      <div className="d-flex justify-content-between align-items-end mb-3 flex-wrap gap-2">
        <div>
          <h2 className="mb-1">
            {officialOnly ? 'Jobs from official company careers pages' : 'Find jobs from across the internet'}
          </h2>
          <div className="text-muted small">
            {officialOnly
              ? <>Live listings pulled directly from each company&apos;s own ATS (Greenhouse / Lever / Ashby).</>
              : <>Live listings from {meta?.providers?.map((p) => p.label).join(' · ') || 'multiple sources'}</>}
            {data.fetched_at && <> · refreshed {timeAgo(data.fetched_at)}</>}
          </div>
        </div>
        <Badge bg="success" pill className="fs-6">
          {data.count} fresh result{data.count === 1 ? '' : 's'}
        </Badge>
      </div>

      {/* ── Search bar ──────────────────────────────────── */}
      <Form onSubmit={submit} className="mb-3">
        <Row className="g-2">
          <Col md={5}>
            <InputGroup>
              <InputGroup.Text><i className="bi bi-search" /></InputGroup.Text>
              <Form.Control
                placeholder='e.g. "software developer", "data analyst"'
                value={q} onChange={(e) => setQ(e.target.value)}
              />
            </InputGroup>
          </Col>
          <Col md={4}>
            <InputGroup>
              <InputGroup.Text><i className="bi bi-geo-alt" /></InputGroup.Text>
              <Form.Control
                placeholder="City or region (optional)"
                value={location} onChange={(e) => setLocation(e.target.value)}
              />
            </InputGroup>
          </Col>
          <Col md={3} className="d-grid">
            <Button type="submit" variant="primary" disabled={loading}>
              {loading ? <Spinner size="sm" /> : <><i className="bi bi-search me-1" />Search</>}
            </Button>
          </Col>
        </Row>
      </Form>

      <Row className="g-3">
        {/* ── Filters sidebar ─────────────────────────── */}
        <Col lg={3}>
          <Card className="shadow-sm">
            <Card.Header className="d-flex justify-content-between align-items-center">
              <strong>Filters</strong>
              <Button variant="link" size="sm" className="p-0" onClick={clearAll}>Clear</Button>
            </Card.Header>
            <Card.Body className="small">
              <Form.Group className="mb-3">
                <Form.Label className="small text-muted mb-1">Employment type</Form.Label>
                <Form.Select size="sm" value={etype} onChange={(e) => setEtype(e.target.value)}>
                  <option value="">Any</option>
                  {Object.entries(EMPLOYMENT_LABELS).map(([k, v]) => (
                    <option key={k} value={k}>{v}</option>
                  ))}
                </Form.Select>
              </Form.Group>

              <Form.Group className="mb-3">
                <Form.Label className="small text-muted mb-1">Experience level</Form.Label>
                <Form.Select size="sm" value={xlevel} onChange={(e) => setXlevel(e.target.value)}>
                  <option value="">Any</option>
                  {Object.entries(EXPERIENCE_LABELS).map(([k, v]) => (
                    <option key={k} value={k}>{v}</option>
                  ))}
                </Form.Select>
              </Form.Group>

              <Form.Group className="mb-3">
                <Form.Label className="small text-muted mb-1">Country</Form.Label>
                <Form.Select size="sm" value={country} onChange={(e) => setCountry(e.target.value)}>
                  {COUNTRY_OPTIONS.map(([code, label]) => (
                    <option key={code || 'any'} value={code}>{label}</option>
                  ))}
                </Form.Select>
              </Form.Group>

              <Form.Group className="mb-3">
                <Form.Label className="small text-muted mb-1">
                  Posted within <strong>{maxDays}</strong> day{maxDays === 1 ? '' : 's'}
                </Form.Label>
                <Form.Range min={1} max={30} value={maxDays}
                            onChange={(e) => setMaxDays(parseInt(e.target.value, 10))} />
              </Form.Group>

              <Form.Check
                type="switch"
                id="remote-only"
                label="Remote only"
                checked={remoteOnly}
                onChange={(e) => setRemote(e.target.checked)}
                className="mb-2"
              />

              <Form.Check
                type="switch"
                id="official-only"
                label={<>Company careers only <i className="bi bi-building text-primary" /></>}
                checked={officialOnly}
                onChange={(e) => setOfficial(e.target.checked)}
                className="mb-3"
              />
              {officialOnly && (
                <div className="small text-muted mb-3">
                  Only listings posted directly on the company&apos;s own careers page
                  (Greenhouse / Lever / Ashby).
                </div>
              )}

              <Button variant="outline-primary" size="sm" className="w-100" onClick={() => search()}>
                Apply filters
              </Button>

              {/* Provider stats */}
              {Object.keys(data.sources || {}).length > 0 && (
                <div className="mt-4">
                  <div className="text-muted text-uppercase small mb-2">Sources</div>
                  {Object.entries(data.sources)
                    .sort(([, a], [, b]) => (b.count || 0) - (a.count || 0))
                    .map(([id, s]) => (
                    <div key={id} className="d-flex justify-content-between align-items-center mb-1">
                      <span className={s.ok ? '' : 'text-danger'}>
                        {s.category === 'company' && (
                          <i className="bi bi-building text-primary me-1" title="Direct from company" />
                        )}
                        {s.label}
                      </span>
                      <Badge bg={s.ok ? 'light' : 'danger'} text={s.ok ? 'dark' : undefined}>
                        {s.count}
                      </Badge>
                    </div>
                  ))}
                </div>
              )}
            </Card.Body>
          </Card>
        </Col>

        {/* ── Results grid ───────────────────────────── */}
        <Col lg={9}>
          {loading && data.results.length === 0 ? (
            <div className="text-center p-5"><Spinner /></div>
          ) : data.results.length === 0 ? (
            <Alert variant="light">
              <i className="bi bi-info-circle me-2" />
              No jobs match your filters. Try widening the date range or clearing filters.
            </Alert>
          ) : (
            <>
              {/* Results meta bar */}
              <div className="d-flex justify-content-between align-items-center mb-2 small">
                <div className="text-muted">
                  Showing <strong>{page * pageSize + 1}</strong>–
                  <strong>{Math.min((page + 1) * pageSize, data.results.length)}</strong>{' '}
                  of <strong>{data.results.length}</strong> jobs
                </div>
                <div className="d-flex align-items-center gap-2">
                  <span className="text-muted">Per page</span>
                  <Form.Select size="sm" style={{ width: 80 }}
                               value={pageSize}
                               onChange={(e) => { setPageSize(parseInt(e.target.value, 10)); setPage(0); }}>
                    {PAGE_SIZE_OPTIONS.map((n) => <option key={n} value={n}>{n}</option>)}
                  </Form.Select>
                </div>
              </div>

              <Row className="g-3">
                {pageItems.map((j) => (
                  <Col md={6} key={j.id}>
                    <JobCard job={j} onOpen={() => setSelected(j)} />
                  </Col>
                ))}
              </Row>

              {pageCount > 1 && (
                <Pagination className="mt-4 justify-content-center">
                  <Pagination.First  disabled={page === 0} onClick={() => setPage(0)} />
                  <Pagination.Prev   disabled={page === 0} onClick={() => setPage((p) => p - 1)} />
                  <Pagination.Item active>{page + 1} / {pageCount}</Pagination.Item>
                  <Pagination.Next   disabled={page >= pageCount - 1} onClick={() => setPage((p) => p + 1)} />
                  <Pagination.Last   disabled={page >= pageCount - 1} onClick={() => setPage(pageCount - 1)} />
                </Pagination>
              )}
            </>
          )}
        </Col>
      </Row>

      {/* ── Job detail offcanvas ─────────────────────── */}
      <Offcanvas show={!!selected} onHide={() => setSelected(null)}
                 placement="end" style={{ width: 'min(680px, 95vw)' }}>
        <Offcanvas.Header closeButton>
          <Offcanvas.Title>{selected?.title}</Offcanvas.Title>
        </Offcanvas.Header>
        <Offcanvas.Body>
          {!selected ? null : (
            <>
              <Stack direction="horizontal" gap={2} className="mb-2 flex-wrap">
                <Badge bg="dark">{selected.source_label}</Badge>
                {selected.is_remote && <Badge bg="info">Remote</Badge>}
                {selected.employment_type && (
                  <Badge bg="primary">{EMPLOYMENT_LABELS[selected.employment_type]}</Badge>
                )}
                {selected.experience_level && (
                  <Badge bg="secondary">{EXPERIENCE_LABELS[selected.experience_level]}</Badge>
                )}
                <Badge bg="light" text="dark">Posted {timeAgo(selected.posted_at)}</Badge>
              </Stack>
              <div className="text-muted mb-3">
                <strong>{selected.company}</strong>{selected.location ? ` · ${selected.location}` : ''}
                {fmtSalary(selected.salary_min, selected.salary_max, selected.salary_currency) && (
                  <> · <span className="text-success">
                    {fmtSalary(selected.salary_min, selected.salary_max, selected.salary_currency)}
                  </span></>
                )}
              </div>

              {selected.tags?.length > 0 && (
                <div className="mb-3">
                  {selected.tags.map((t) => (
                    <Badge key={t} bg="light" text="dark" className="me-1">{t}</Badge>
                  ))}
                </div>
              )}

              <Button variant="primary" href={selected.apply_url}
                      target="_blank" rel="noopener noreferrer" className="mb-3">
                <i className="bi bi-box-arrow-up-right me-1" />
                Apply on {selected.source_label}
              </Button>

              <hr />
              {/* Provider-supplied HTML — sandbox via iframe srcDoc to prevent
                  any script execution inside our SPA origin. */}
              <iframe
                title="job-description"
                srcDoc={`<html><head><base target="_blank"><style>
                  body{font-family:system-ui,sans-serif;font-size:14px;line-height:1.5;
                       color:#212529;padding:0 4px;}
                  a{color:#0d6efd;}
                  img{max-width:100%;}
                </style></head><body>${selected.description_html || '<em>No description.</em>'}</body></html>`}
                sandbox=""
                style={{ width: '100%', height: 540, border: 0 }}
              />
            </>
          )}
        </Offcanvas.Body>
      </Offcanvas>
    </>
  );
}

/* ────────────────────────────────────────────────────────────
   Card
   ──────────────────────────────────────────────────────────── */
function JobCard({ job, onOpen }) {
  return (
    <Card className="shadow-sm h-100" role="button" onClick={onOpen}
          style={{ cursor: 'pointer' }}>
      <Card.Body>
        <div className="d-flex gap-3">
          {job.company_logo ? (
            <img src={job.company_logo} alt="" width={48} height={48}
                 style={{ objectFit: 'contain', borderRadius: 6 }} />
          ) : (
            <div className="bg-light rounded d-flex align-items-center justify-content-center"
                 style={{ width: 48, height: 48 }}>
              <i className="bi bi-building text-muted" />
            </div>
          )}
          <div className="flex-grow-1 min-width-0">
            <Card.Title className="h6 mb-1 text-truncate">{job.title}</Card.Title>
            <div className="text-muted small text-truncate">
              {job.company} {job.location ? `· ${job.location}` : ''}
            </div>
            <Stack direction="horizontal" gap={1} className="mt-2 flex-wrap">
              <Badge bg="dark" className="small">{job.source_label}</Badge>
              {job.is_remote && <Badge bg="info" className="small">Remote</Badge>}
              {job.employment_type && (
                <Badge bg="primary" className="small">
                  {EMPLOYMENT_LABELS[job.employment_type]}
                </Badge>
              )}
              {job.experience_level && (
                <Badge bg="secondary" className="small">
                  {EXPERIENCE_LABELS[job.experience_level]}
                </Badge>
              )}
            </Stack>
          </div>
        </div>
        <div className="text-muted small mt-2">
          <i className="bi bi-clock me-1" />Posted {timeAgo(job.posted_at)}
        </div>
      </Card.Body>
    </Card>
  );
}
