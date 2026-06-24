import { useEffect, useState } from 'react';
import { Alert, Col, Row, Spinner } from 'react-bootstrap';

import { studentsApi } from '@api/students.api';
import StatCard from '@components/StatCard.jsx';
import ActivityFeed from '@components/ActivityFeed.jsx';
import ProfileChecklist from '@components/ProfileChecklist.jsx';
import ChartCard from '@components/charts/ChartCard.jsx';
import TrendArea from '@components/charts/TrendArea.jsx';
import StatusDonut from '@components/charts/StatusDonut.jsx';
import ScoreGauge from '@components/charts/ScoreGauge.jsx';

export default function DashboardPage() {
  const [data, setData]   = useState(null);   // /students/me/dashboard/
  const [stats, setStats] = useState(null);   // /analytics/student/
  const [error, setError] = useState(null);

  useEffect(() => {
    studentsApi.dashboard()
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.error?.message || 'Failed to load dashboard.'));
    studentsApi.analytics()
      .then((res) => setStats(res.data))
      .catch(() => setStats({}));
  }, []);

  if (error) return <Alert variant="warning">{error}</Alert>;
  if (!data) return <div className="text-center p-5"><Spinner /></div>;

  const cards = [
    { label: 'Resumes',         value: data.resumes_count ?? 0,            to: '/student/resumes',         icon: 'file-earmark-text', accent: '#4f46e5' },
    { label: 'Applications',    value: data.applications_count ?? 0,       to: '/student/applications',    icon: 'send',              accent: '#06b6d4' },
    { label: 'Recommendations', value: data.recommendations_count ?? 0,    to: '/student/recommendations', icon: 'stars',             accent: '#10b981' },
    { label: 'Profile',         value: `${data.profile_completion ?? 0}%`, to: '/student/profile',         icon: 'person-badge',      accent: '#f59e0b' },
  ];

  return (
    <>
      <h2 className="mb-4">Welcome back 👋</h2>

      <Row className="g-3">
        {cards.map((c) => (
          <Col sm={6} xl={3} key={c.label}><StatCard {...c} /></Col>
        ))}
      </Row>

      <Row className="g-3 mt-1">
        <Col lg={8}>
          <ChartCard title="Applications over time" subtitle="Last 30 days">
            <TrendArea data={stats?.timeseries || []} label="Applications" />
          </ChartCard>
        </Col>
        <Col lg={4}>
          <ChartCard title="By status">
            <StatusDonut data={stats?.by_status || []} nameKey="status" />
          </ChartCard>
        </Col>
      </Row>

      <Row className="g-3 mt-1">
        <Col lg={4}>
          <ChartCard title="Average match" subtitle="Across your applications" height={210}>
            <ScoreGauge value={stats?.avg_score ?? null} />
          </ChartCard>
        </Col>
        <Col lg={4}><ProfileChecklist data={data} /></Col>
        <Col lg={4}><ActivityFeed limit={6} /></Col>
      </Row>
    </>
  );
}
