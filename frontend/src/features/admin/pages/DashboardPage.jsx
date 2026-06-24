import { useEffect, useState } from 'react';
import { Col, Row, Spinner } from 'react-bootstrap';

import { adminApi } from '@api/admin.api';
import StatCard from '@components/StatCard.jsx';
import ChartCard from '@components/charts/ChartCard.jsx';
import TrendArea from '@components/charts/TrendArea.jsx';
import StatusDonut from '@components/charts/StatusDonut.jsx';

export default function DashboardPage() {
  const [data, setData] = useState(null);

  useEffect(() => {
    adminApi.overview().then((res) => setData(res.data)).catch(() => setData({}));
  }, []);

  if (!data) return <div className="text-center p-5"><Spinner /></div>;

  const cards = [
    { label: 'Total users',     value: data.users_total ?? 0,       to: '/admin/users',                icon: 'people',      accent: '#4f46e5' },
    { label: 'Students',        value: data.students_total ?? 0,    to: '/admin/users?role=STUDENT',   icon: 'mortarboard', accent: '#06b6d4' },
    { label: 'Recruiters',      value: data.recruiters_total ?? 0,  to: '/admin/users?role=RECRUITER', icon: 'briefcase',   accent: '#10b981' },
    { label: 'Pending companies', value: data.companies_pending ?? 0, to: '/admin/companies',         icon: 'patch-check', accent: '#f59e0b' },
    { label: 'Active jobs',     value: data.active_jobs ?? 0,       to: '/admin/users',                icon: 'kanban',      accent: '#8b5cf6' },
    { label: 'External jobs',   value: data.external_postings ?? 0, to: '/admin/users',                icon: 'globe2',      accent: '#f43f5e' },
  ];

  return (
    <>
      <h2 className="mb-4">Platform overview</h2>

      <Row className="g-3">
        {cards.map((c) => <Col sm={6} xl={4} key={c.label}><StatCard {...c} /></Col>)}
      </Row>

      <Row className="g-3 mt-1">
        <Col lg={8}>
          <ChartCard title="Applications" subtitle="Last 30 days">
            <TrendArea data={data.applications_timeseries || []} label="Applications" />
          </ChartCard>
        </Col>
        <Col lg={4}>
          <ChartCard title="Users by role">
            <StatusDonut data={data.by_role || []} nameKey="role" />
          </ChartCard>
        </Col>
      </Row>

      <Row className="g-3 mt-1">
        <Col lg={12}>
          <ChartCard title="New users" subtitle="Last 30 days" height={220}>
            <TrendArea data={data.users_timeseries || []} color="#06b6d4" label="New users" />
          </ChartCard>
        </Col>
      </Row>
    </>
  );
}
