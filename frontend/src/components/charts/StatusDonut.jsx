import { Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';

import { CHART, STATUS_COLORS } from './palette';
import ChartEmpty from './ChartEmpty';

function label(s) {
  return String(s).charAt(0) + String(s).slice(1).toLowerCase();
}

/** Donut for `[{ <nameKey>, count }]` (e.g. status / role breakdowns). */
export default function StatusDonut({ data = [], nameKey = 'status', valueKey = 'count' }) {
  const rows = (data || []).filter((d) => (d[valueKey] || 0) > 0);
  if (!rows.length) return <ChartEmpty text="Nothing to show yet" />;
  return (
    <ResponsiveContainer width="100%" height="100%">
      <PieChart>
        <Pie
          data={rows} dataKey={valueKey} nameKey={nameKey}
          innerRadius="55%" outerRadius="82%" paddingAngle={2}
        >
          {rows.map((r, i) => (
            <Cell key={r[nameKey]} fill={STATUS_COLORS[r[nameKey]] || CHART.series[i % CHART.series.length]} />
          ))}
        </Pie>
        <Tooltip formatter={(v, n) => [v, label(n)]} />
        <Legend verticalAlign="bottom" height={26} formatter={label} wrapperStyle={{ fontSize: 12 }} />
      </PieChart>
    </ResponsiveContainer>
  );
}
