import React, { useEffect, useState } from "react";

const API_BASE = "http://localhost:8000";

export default function App() {
  const [stats, setStats] = useState({ total_vehicles: 0, by_type: [], by_color: [], by_direction: [] });
  const [events, setEvents] = useState([]);
  const [connected, setConnected] = useState(false);

  const loadData = async () => {
    try {
      const [sRes, eRes] = await Promise.all([fetch(`${API_BASE}/stats`), fetch(`${API_BASE}/events?limit=20`)]);
      if (!sRes.ok || !eRes.ok) throw new Error("API error");
      setStats(await sRes.json());
      const eJson = await eRes.json();
      setEvents(eJson.events || []);
      setConnected(true);
    } catch {
      setConnected(false);
    }
  };

  useEffect(() => {
    loadData();
    const timer = setInterval(loadData, 2000);
    return () => clearInterval(timer);
  }, []);

  return (
    <div style={{ maxWidth: "1100px", margin: "0 auto", padding: "24px" }}>
      <h1>Real-Time Vehicle Analytics (React)</h1>
      <p style={{ color: connected ? "#34d399" : "#f87171" }}>
        {connected ? "● Live (2s)" : "● API Disconnected"} | Total Vehicles: {stats.total_vehicles ?? 0}
      </p>

      <h3>Color Breakdown</h3>
      <ul>
        {(stats.by_color || []).map((c) => (
          <li key={c.color}>{c.color}: {c.count}</li>
        ))}
      </ul>

      <h3>Recent Events</h3>
      <table border="1" cellPadding="8" style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr>
            <th>ID</th>
            <th>Vehicle ID</th>
            <th>Type</th>
            <th>Color</th>
            <th>Direction</th>
            <th>Crossed At</th>
          </tr>
        </thead>
        <tbody>
          {events.map((ev) => (
            <tr key={ev.id}>
              <td>{ev.id}</td>
              <td>{ev.vehicle_id}</td>
              <td>{ev.vehicle_type}</td>
              <td>{ev.color}</td>
              <td>{ev.direction}</td>
              <td>{new Date(ev.crossed_at).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
