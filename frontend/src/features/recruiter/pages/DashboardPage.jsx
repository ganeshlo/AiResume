import { useEffect, useState } from 'react';
import { Card, Col, Row, Spinner } from 'react-bootstrap';
import { Link } from 'react-router-dom';

import client from '@api/client';
import StatCard from '@components/StatCard.jsx';
import ChartCard from '@components/charts/ChartCard.jsx';
import TrendArea from '@components/charts/TrendArea.jsx';
import StatusDonut from '@components/charts/StatusDonut.jsx';
import ScoreGauge from '@components/charts/ScoreGauge.jsx';
import Funnel from '@components/charts/Funnel.jsx';

export default function DashboardPage() {
  const [data, setData] = useState(null);

  useEffect(() => {
    client.get('/analytics/recruiter/').then((res) => setData(res.data)).catch(() => setData({}));
  }, []);

  if (!data) return <div className="text-center p-5"><Spinner /></div>;

  const cards = [
    { label: 'Active jobs',      value: data.active_jobs ?? 0,      to: '/recruiter/jobs',     icon: 'briefcase',       accent: '#4f46e5' },
    { label: 'Total applicants', value: data.total_applicants ?? 0, to: '/recruiter/pipeline', icon: 'people',          accent: '#06b6d4' },
    { label: 'In review',        value: data.in_review ?? 0,        to: '/recruiter/pipeline', icon: 'hourglass-split', accent: '#f59e0b' },
    { label: 'Hired (30 d)',     value: data.hired_30d ?? 0,        to: '/recruiter/pipeline', icon: 'trophy',          accent: '#10b981' },
  ];

  const topJobs = data.top_jobs || [];

  return (
    <>
      <h2 className="mb-4">Recruiter dashboard</h2>

      <Row className="g-3">
        {cards.map((c) => <Col sm={6} xl={3} key={c.label}><StatCard {...c} /></Col>)}
      </Row>

      <Row className="g-3 mt-1">
        <Col lg={7}>
          <ChartCard title="Applicants over time" subtitle="Last 30 days">
            <TrendArea data={data.timeseries || []} label="Applicants" />
          </ChartCard>
        </Col>
        <Col lg={5}>
          <ChartCard title="Hiring funnel" subtitle="Candidates reaching each stage">
            <Funnel data={data.funnel || []} />
          </ChartCard>
        </Col>
      </Row>

      <Row className="g-3 mt-1">
        <Col lg={4}>
          <ChartCard title="Applications by status" height={230}>
            <StatusDonut data={data.applications_by_status || []} nameKey="status" />
          </ChartCard>
        </Col>
        <Col lg={4}>
          <ChartCard title="Average match" subtitle="Across all applicants" height={230}>
            <ScoreGauge value={data.avg_match_score ?? null} />
          </ChartCard>
        </Col>
        <Col lg={4}>
          <Card className="shadow-sm h-100">
            <Card.Header className="bg-white fw-semibold">Top jobs by applicants</Card.Header>
            {topJobs.length === 0 ? (
              <Card.Body className="text-muted small">No applicants yet.</Card.Body>
            ) : (
              <Card.Body className="d-flex flex-column gap-2">
                {topJobs.map((j) => (
                  <div key={j.id} className="d-flex justify-content-between align-items-center">
                    <span className="text-truncate me-2">{j.title}</span>
                    <span className="badge bg-primary-subtle text-primary">{j.applicants}</span>
                  </div>
                ))}
              </Card.Body>
            )}
          </Card>
        </Col>
      </Row>

      <Card className="mt-3 shadow-sm">
        <Card.Body className="d-flex flex-wrap gap-2">
          <Link className="btn btn-primary" to="/recruiter/jobs/new">Post a new job</Link>
          <Link className="btn btn-outline-primary" to="/recruiter/pipeline">Review pipeline</Link>
        </Card.Body>
      </Card>
    </>
  );
}
