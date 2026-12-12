import { useEffect, useMemo, useState } from "react";
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, LabelList, Legend, Line, LineChart,
  ReferenceDot, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { loadSummary } from "./api.js";
import { money, num, pct } from "./format.js";

// Chart colours are read from CSS custom properties so light/dark both work.
const css = (name) => `var(${name})`;
const AXIS = { stroke: css("--axis"), tick: { fill: css("--text-secondary"), fontSize: 12 } };
const GRID = <CartesianGrid stroke={css("--grid")} vertical={false} />;

function Tip({ active, payload, label, fmt = (v) => v, labelFmt = (l) => l }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="tooltip">
      <div className="tooltip-label">{labelFmt(label)}</div>
      {payload.map((p) => (
        <div key={p.dataKey} className="tooltip-row">
          <span className="swatch" style={{ background: p.color || p.fill }} />
          <span>{p.name}</span>
          <strong>{fmt(p.value, p.dataKey)}</strong>
        </div>
      ))}
    </div>
  );
}

function Kpi({ label, value, sub, tone }) {
  return (
    <div className={`kpi ${tone ? `kpi-${tone}` : ""}`}>
      <div className="kpi-label">{label}</div>
      <div className="kpi-value">{value}</div>
      {sub && <div className="kpi-sub">{sub}</div>}
    </div>
  );
}

function Card({ title, subtitle, children, className = "" }) {
  return (
    <section className={`card ${className}`}>
      <header>
        <h2>{title}</h2>
        {subtitle && <p>{subtitle}</p>}
      </header>
      {children}
    </section>
  );
}

const PRIORITY_TONE = { High: "critical", Medium: "warning", Low: "neutral" };

function Recommendations({ recs }) {
  return (
    <div className="recs">
      {recs.map((r) => (
        <article key={r.title} className="rec">
          <div className="rec-top">
            <span className={`badge badge-${PRIORITY_TONE[r.priority]}`}>{r.priority}</span>
            <span className="rec-area">{r.area}</span>
            <span className="rec-value">{money(r.value_at_stake)}</span>
          </div>
          <h3>{r.title}</h3>
          <p className="rec-evidence">{r.evidence}</p>
          <p className="rec-action"><strong>Action:</strong> {r.action}</p>
          <p className="rec-metric">Track: {r.metric}</p>
        </article>
      ))}
    </div>
  );
}

function ParetoChart({ data, kpis }) {
  const x = kpis.high_value_customer_share;
  const y = kpis.high_value_revenue_share;
  return (
    <ResponsiveContainer width="100%" height={260}>
      <AreaChart data={data} margin={{ top: 16, right: 24, left: 0, bottom: 4 }}>
        {GRID}
        <XAxis dataKey="customer_pct" type="number" domain={[0, 1]} tickFormatter={(v) => pct(v)} {...AXIS}
               label={{ value: "Share of customers (ranked by revenue)", position: "insideBottom", offset: -2, fill: css("--text-secondary"), fontSize: 12 }} height={40} />
        <YAxis domain={[0, 1]} tickFormatter={(v) => pct(v)} {...AXIS} width={48} />
        <Tooltip content={<Tip labelFmt={(l) => `Top ${pct(l, 1)} of customers`} fmt={(v) => pct(v, 1)} />} />
        <Area type="monotone" dataKey="revenue_pct" name="Cumulative revenue" stroke={css("--series-1")}
              strokeWidth={2} fill={css("--series-1")} fillOpacity={0.12} />
        <ReferenceLine x={x} stroke={css("--text-secondary")} strokeDasharray="4 4" />
        <ReferenceDot x={x} y={y} r={5} fill={css("--series-1")} stroke={css("--surface-1")} strokeWidth={2}
                      label={{ value: `${pct(x)} → ${pct(y)} of revenue`, position: "right", fill: css("--text-primary"), fontSize: 12 }} />
      </AreaChart>
    </ResponsiveContainer>
  );
}

function SegmentChart({ segments }) {
  const data = segments.map((s) => ({ name: s.kmeans_segment, customers: s.customer_share, revenue: s.revenue_share }));
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data} margin={{ top: 16, right: 16, left: 0, bottom: 4 }} barGap={2}>
        {GRID}
        <XAxis dataKey="name" {...AXIS} interval={0} />
        <YAxis tickFormatter={(v) => pct(v)} {...AXIS} width={48} />
        <Tooltip cursor={{ fill: css("--hover") }} content={<Tip fmt={(v) => pct(v, 1)} />} />
        <Legend wrapperStyle={{ fontSize: 12, color: css("--text-secondary") }} />
        <Bar dataKey="customers" name="Share of customers" fill={css("--series-1")} radius={[4, 4, 0, 0]} maxBarSize={36} />
        <Bar dataKey="revenue" name="Share of revenue" fill={css("--series-2")} radius={[4, 4, 0, 0]} maxBarSize={36} />
      </BarChart>
    </ResponsiveContainer>
  );
}

function CategoryMargin({ categories, companyMargin }) {
  const data = categories.map((c) => ({ name: c.category, margin: c.margin, share: c.revenue_share }));
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={data} layout="vertical" margin={{ top: 28, right: 56, left: 8, bottom: 4 }}>
        <CartesianGrid stroke={css("--grid")} horizontal={false} />
        <XAxis type="number" tickFormatter={(v) => pct(v)} {...AXIS} domain={[0, 0.2]} />
        <YAxis type="category" dataKey="name" {...AXIS} width={110} />
        <Tooltip cursor={{ fill: css("--hover") }}
                 content={<Tip fmt={(v) => pct(v, 1)} />} />
        <ReferenceLine x={companyMargin} stroke={css("--text-secondary")} strokeDasharray="4 4"
                       label={{ value: `Company avg ${pct(companyMargin, 1)}`, position: "top", fill: css("--text-secondary"), fontSize: 12 }} />
        <Bar dataKey="margin" name="Profit margin" radius={[0, 4, 4, 0]} maxBarSize={28}>
          {data.map((d) => (
            <Cell key={d.name} fill={d.margin < companyMargin / 2 ? css("--negative") : css("--series-1")} />
          ))}
          <LabelList dataKey="margin" position="right" formatter={(v) => pct(v, 1)} fill={css("--text-primary")} fontSize={12} />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

function SubcategoryProfit({ subcategories }) {
  const data = [...subcategories].sort((a, b) => a.profit - b.profit)
    .map((s) => ({ name: s.sub_category, profit: s.profit, category: s.category, margin: s.margin }));
  return (
    <ResponsiveContainer width="100%" height={420}>
      <BarChart data={data} layout="vertical" margin={{ top: 4, right: 24, left: 8, bottom: 4 }}>
        <CartesianGrid stroke={css("--grid")} horizontal={false} />
        <XAxis type="number" tickFormatter={(v) => money(v)} {...AXIS} />
        <YAxis type="category" dataKey="name" {...AXIS} width={90} interval={0} />
        <Tooltip cursor={{ fill: css("--hover") }} content={({ active, payload }) => {
          if (!active || !payload?.length) return null;
          const d = payload[0].payload;
          return (
            <div className="tooltip">
              <div className="tooltip-label">{d.name} <span className="muted">· {d.category}</span></div>
              <div className="tooltip-row"><span>Profit</span><strong>{money(d.profit, 1)}</strong></div>
              <div className="tooltip-row"><span>Margin</span><strong>{pct(d.margin, 1)}</strong></div>
            </div>
          );
        }} />
        <ReferenceLine x={0} stroke={css("--axis")} />
        <Bar dataKey="profit" name="Profit" maxBarSize={16}>
          {data.map((d) => (
            <Cell key={d.name} fill={d.profit < 0 ? css("--negative") : css("--series-1")} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

function DiscountChart({ bands, category }) {
  const data = bands.filter((b) => b.category === category).map((b) => ({ band: b.discount_band, margin: b.margin, lines: b.lines }));
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={data} margin={{ top: 20, right: 16, left: 0, bottom: 4 }}>
        {GRID}
        <XAxis dataKey="band" {...AXIS} />
        <YAxis tickFormatter={(v) => pct(v)} {...AXIS} width={52} />
        <Tooltip cursor={{ fill: css("--hover") }} content={<Tip fmt={(v) => pct(v, 1)} labelFmt={(l) => `Discount ${l}`} />} />
        <ReferenceLine y={0} stroke={css("--axis")} />
        <Bar dataKey="margin" name="Margin" maxBarSize={40} radius={[4, 4, 0, 0]}>
          {data.map((d) => <Cell key={d.band} fill={d.margin < 0 ? css("--negative") : css("--series-1")} />)}
          <LabelList dataKey="margin" position="top" formatter={(v) => pct(v)} fill={css("--text-primary")} fontSize={12} />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

function TrendChart({ trend }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <LineChart data={trend} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
        {GRID}
        <XAxis dataKey="month" {...AXIS} interval={5} />
        <YAxis tickFormatter={(v) => money(v)} {...AXIS} width={56} />
        <Tooltip cursor={{ stroke: css("--axis") }} content={<Tip fmt={(v) => money(v, 1)} />} />
        <Legend wrapperStyle={{ fontSize: 12 }} />
        <Line type="monotone" dataKey="revenue" name="Revenue" stroke={css("--series-1")} strokeWidth={2} dot={false} activeDot={{ r: 5 }} />
        <Line type="monotone" dataKey="profit" name="Profit" stroke={css("--series-2")} strokeWidth={2} dot={false} activeDot={{ r: 5 }} />
      </LineChart>
    </ResponsiveContainer>
  );
}

function ChurnTable({ rows }) {
  const [q, setQ] = useState("");
  const filtered = useMemo(() => rows.filter((r) =>
    `${r.customer_name} ${r.customer_id} ${r.region} ${r.segment}`.toLowerCase().includes(q.toLowerCase())), [rows, q]);
  return (
    <>
      <input className="search" placeholder="Search name, ID, region…" value={q} onChange={(e) => setQ(e.target.value)} />
      <div className="table-wrap">
        <table>
          <thead>
            <tr><th>Customer</th><th>Segment</th><th>Region</th><th>K-Means segment</th>
              <th className="r">Days since order</th><th className="r">Orders</th><th className="r">Lifetime revenue</th></tr>
          </thead>
          <tbody>
            {filtered.map((r) => (
              <tr key={r.customer_id}>
                <td><div>{r.customer_name}</div><div className="muted small">{r.customer_id}</div></td>
                <td>{r.segment}</td><td>{r.region}</td><td>{r.kmeans_segment}</td>
                <td className="r">{r.recency}</td><td className="r">{r.frequency}</td><td className="r">{money(r.monetary, 1)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="muted small">{filtered.length} of {rows.length} accounts · total {money(filtered.reduce((s, r) => s + r.monetary, 0))}</p>
    </>
  );
}

function SegmentTable({ segments }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr><th>Segment</th><th className="r">Customers</th><th className="r">Revenue</th>
            <th className="r">Avg recency (d)</th><th className="r">Avg orders</th><th className="r">Avg spend</th><th className="r">High-value</th></tr>
        </thead>
        <tbody>
          {segments.map((s) => (
            <tr key={s.kmeans_segment}>
              <td>{s.kmeans_segment}</td>
              <td className="r">{num(s.customers)} <span className="muted">({pct(s.customer_share)})</span></td>
              <td className="r">{money(s.revenue)} <span className="muted">({pct(s.revenue_share)})</span></td>
              <td className="r">{Math.round(s.avg_recency)}</td>
              <td className="r">{s.avg_frequency.toFixed(1)}</td>
              <td className="r">{money(s.avg_monetary, 1)}</td>
              <td className="r">{s.high_value_customers}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function App() {
  const [state, setState] = useState({ loading: true });
  const [discountCat, setDiscountCat] = useState("Furniture");

  useEffect(() => {
    loadSummary().then(({ data, source }) => setState({ data, source })).catch((e) => setState({ error: String(e) }));
  }, []);

  if (state.loading) return <div className="center">Loading analytics…</div>;
  if (state.error) return <div className="center">Could not load data: {state.error}</div>;

  const { data, source } = state;
  const k = data.kpis;

  return (
    <div className="app">
      <header className="top">
        <div>
          <h1>Retail Customer Analytics & Revenue Optimization</h1>
          <p className="muted">
            Sample Superstore · {num(k.transactions)} transactions · {num(k.customers)} customers · {k.date_from} to {k.date_to}
          </p>
        </div>
        <span className={`source ${source}`}>{source === "api" ? "Live · FastAPI" : "Bundled data"}</span>
      </header>

      <div className="kpis">
        <Kpi label="Revenue" value={money(k.revenue, 0)} sub={`${num(k.orders)} orders`} />
        <Kpi label="Profit margin" value={pct(k.margin, 1)} sub={`${money(k.profit)} profit`} />
        <Kpi label="High-value tier" value={`${pct(k.high_value_customer_share)} → ${pct(k.high_value_revenue_share)}`}
             sub={`${k.high_value_customers} customers drive ${pct(k.high_value_revenue_share)} of revenue`} />
        <Kpi label="High churn risk" value={`${k.churn_risk_customers} accounts`}
             sub={`${money(k.churn_risk_revenue)} revenue · no order in ${data.config.churn_recency_days}+ days`} tone="critical" />
        <Kpi label="Furniture margin" value={pct(k.furniture_margin, 1)}
             sub={`${pct(k.furniture_revenue_share)} of revenue vs ${pct(k.margin, 1)} company avg`} tone="warning" />
      </div>

      <Card title="Recommended actions" subtitle="Each action is tied to the observed figure behind it">
        <Recommendations recs={data.recommendations} />
      </Card>

      <div className="grid-2">
        <Card title="Revenue concentration" subtitle="Cumulative revenue by customers ranked from highest spend">
          <ParetoChart data={data.pareto} kpis={k} />
        </Card>
        <Card title={`K-Means segments (k = ${k.kmeans_k})`} subtitle="Clustered on log-scaled recency, frequency and monetary value">
          <SegmentChart segments={data.segments} />
        </Card>
      </div>

      <Card title="Segment profiles">
        <SegmentTable segments={data.segments} />
      </Card>

      <div className="grid-2">
        <Card title="Margin by category" subtitle="Red = below half the company average">
          <CategoryMargin categories={data.categories} companyMargin={k.margin} />
        </Card>
        <Card title="Margin by discount level"
              subtitle={
                <span className="seg-control">
                  {data.categories.map((c) => (
                    <button key={c.category} className={c.category === discountCat ? "on" : ""}
                            onClick={() => setDiscountCat(c.category)}>{c.category}</button>
                  ))}
                </span>
              }>
          <DiscountChart bands={data.discount_bands} category={discountCat} />
        </Card>
      </div>

      <div className="grid-2">
        <Card title="Profit by sub-category" subtitle="Loss-makers in red">
          <SubcategoryProfit subcategories={data.subcategories} />
        </Card>
        <Card title="Monthly revenue and profit">
          <TrendChart trend={data.trend} />
        </Card>
      </div>

      <Card title={`High-churn accounts (${data.churn.length})`}
            subtitle={`High-value customers with no order in ${data.config.churn_recency_days}+ days, as of ${k.snapshot_date}`}>
        <ChurnTable rows={data.churn} />
      </Card>

      <footer className="muted small">
        High-value tier = smallest set of customers making up {pct(data.config.high_value_revenue_share)} of revenue.
        Churn risk = high-value and recency over {data.config.churn_recency_days} days. Median gap between a customer's orders: {k.median_order_gap_days} days.
      </footer>
    </div>
  );
}
