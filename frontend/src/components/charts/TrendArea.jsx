import {
  Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts';

import { CHART } from './palette';
import ChartEmpty from './ChartEmpty';

function fmtDate(d) {
  const dt = new Date(d);
  if (Number.isNaN(dt.getTime())) return d;
  return dt.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
}

/** Area chart for a `[{ date, count }]` daily series. */
export default function TrendArea({ data = [], color = CHART.primary, label = 'Count' }) {
  if (!data.length) return <ChartEmpty />;
  const gid = `grad-${color.replace('#', '')}`;
  return (
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={data} margin={{ top: 6, right: 10, left: -18, bottom: 0 }}>
        <defs>
          <linearGradient id={gid} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity={0.28} />
            <stop offset="100%" stopColor={color} stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke={CHART.grid} vertical={false} />
        <XAxis
          dataKey="date" tickFormatter={fmtDate} minTickGap={26}
          tick={{ fontSize: 11, fill: CHART.axis }} axisLine={false} tickLine={false}
        />
        <YAxis
          allowDecimals={false} width={28}
          tick={{ fontSize: 11, fill: CHART.axis }} axisLine={false} tickLine={false}
        />
        <Tooltip labelFormatter={fmtDate} formatter={(v) => [v, label]} />
        <Area type="monotone" dataKey="count" stroke={color} strokeWidth={2} fill={`url(#${gid})`} />
      </AreaChart>
    </ResponsiveContainer>
  );
}
