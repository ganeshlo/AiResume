import {
  Bar, BarChart, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts';

import { CHART } from './palette';
import ChartEmpty from './ChartEmpty';

/** Horizontal funnel for `[{ stage, count }]`. */
export default function Funnel({ data = [] }) {
  if (!data.some((d) => (d.count || 0) > 0)) return <ChartEmpty text="No applicants yet" />;
  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={data} layout="vertical" margin={{ top: 4, right: 30, left: 8, bottom: 0 }}>
        <XAxis type="number" hide allowDecimals={false} />
        <YAxis
          type="category" dataKey="stage" width={86}
          tick={{ fontSize: 12, fill: CHART.axis }} axisLine={false} tickLine={false}
        />
        <Tooltip formatter={(v) => [v, 'Candidates']} />
        <Bar dataKey="count" radius={[0, 6, 6, 0]} barSize={18}>
          {data.map((d, i) => <Cell key={d.stage} fill={CHART.series[i % CHART.series.length]} />)}
          <LabelList dataKey="count" position="right" style={{ fontSize: 12, fill: '#475569' }} />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
