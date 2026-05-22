import { useEffect, useState } from "react";
import { Activity, AlertTriangle, Gauge, TimerReset } from "lucide-react";
import { Area, AreaChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api.js";
import MetricCard from "../components/MetricCard.jsx";

export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [series, setSeries] = useState([]);
  const [models, setModels] = useState([]);

  useEffect(() => {
    async function load() {
      const [summaryData, timeseriesData, modelsData] = await Promise.all([
        api.metricsSummary(),
        api.metricsTimeseries(),
        api.metricsModels(),
      ]);
      setSummary(summaryData);
      setSeries(timeseriesData);
      setModels(modelsData);
    }
    load();
  }, []);

  return (
    <section className="page dashboard-page">
      <header className="page-header">
        <div>
          <p className="eyebrow">Operational telemetry</p>
          <h1>Inference dashboard</h1>
        </div>
      </header>

      <div className="metrics-grid">
        <MetricCard icon={Activity} label="Requests" value={summary?.total_requests ?? 0} />
        <MetricCard icon={Gauge} label="Avg latency" value={`${Math.round(summary?.average_latency_ms ?? 0)} ms`} />
        <MetricCard icon={TimerReset} label="P95 latency" value={`${Math.round(summary?.p95_latency_ms ?? 0)} ms`} />
        <MetricCard icon={AlertTriangle} label="Errors" value={summary?.errors ?? 0} tone="danger" />
      </div>

      <div className="chart-grid">
        <div className="panel">
          <h2>Throughput</h2>
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={series}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="bucket" tickFormatter={(value) => new Date(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })} />
              <YAxis />
              <Tooltip />
              <Area type="monotone" dataKey="requests" stroke="#2563eb" fill="#bfdbfe" />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="panel">
          <h2>Latency</h2>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={series}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="bucket" tickFormatter={(value) => new Date(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })} />
              <YAxis />
              <Tooltip />
              <Line type="monotone" dataKey="avg_latency_ms" stroke="#059669" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Provider</th>
              <th>Model</th>
              <th>Requests</th>
              <th>Avg latency</th>
              <th>Errors</th>
            </tr>
          </thead>
          <tbody>
            {models.map((row) => (
              <tr key={`${row.provider}-${row.model}`}>
                <td>{row.provider}</td>
                <td>{row.model}</td>
                <td>{row.requests}</td>
                <td>{Math.round(row.avg_latency_ms)} ms</td>
                <td>{row.errors}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
