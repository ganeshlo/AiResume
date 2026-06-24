import { PolarAngleAxis, RadialBar, RadialBarChart, ResponsiveContainer } from 'recharts';

import { CHART } from './palette';

/** Radial gauge for a 0..1 score (e.g. average match score). */
export default function ScoreGauge({ value }) {
  const pct = value == null ? 0 : Math.max(0, Math.min(100, Math.round(value * 100)));
  const data = [{ name: 'score', value: pct, fill: CHART.primary }];
  return (
    <div className="position-relative h-100">
      <ResponsiveContainer width="100%" height="100%">
        <RadialBarChart
          innerRadius="72%" outerRadius="100%" data={data}
          startAngle={90} endAngle={-270}
        >
          <PolarAngleAxis type="number" domain={[0, 100]} tick={false} />
          <RadialBar dataKey="value" cornerRadius={20} background={{ fill: '#eef0f5' }} />
        </RadialBarChart>
      </ResponsiveContainer>
      <div className="position-absolute top-50 start-50 translate-middle text-center">
        <div className="h3 mb-0 fw-bold">{value == null ? '—' : `${pct}%`}</div>
        <div className="text-muted small">avg match</div>
      </div>
    </div>
  );
}
