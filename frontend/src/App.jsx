
import { useEffect, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

function App() {
  const [vehicles, setVehicles] = useState([]);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hello! I'm VehicleGPT. Ask me about battery temperature, fuel efficiency, or vehicle warning history.",
    },
  ]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function loadVehicles() {
    try {
      const response = await fetch(`${API}/vehicles`);
      if (!response.ok) throw new Error("Could not load vehicle data.");
      const result = await response.json();
      setVehicles(result.data || []);
      setError("");
    } catch {
      setError("Cannot connect to the backend. Make sure FastAPI is running.");
    }
  }

  useEffect(() => {
    loadVehicles();
  }, []);

  async function sendQuestion(event) {
    event.preventDefault();

    const text = question.trim();
    if (!text || loading) return;

    setMessages((previous) => [
      ...previous,
      { role: "user", text },
    ]);
    setQuestion("");
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: text }),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail?.[0]?.msg || "Request failed.");
      }

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text: result.answer || "No answer received.",
          mode: result.ai_mode,
        },
      ]);
    } catch (err) {
      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text: `Sorry, I couldn't get an answer. ${err.message}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  const latest = vehicles[0];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">V</div>
          <div>
            <h2>VehicleGPT</h2>
            <span>LOCAL AI ASSISTANT</span>
          </div>
        </div>

        <div className="side-label">WORKSPACE</div>
        <div className="nav-item active">▦ &nbsp; Vehicle Dashboard</div>
        <div className="nav-item">✧ &nbsp; AI Assistant</div>

        <div className="sidebar-bottom">
          <div className="status-dot" />
          <div>
            <strong>Local AI</strong>
            <span>Designed for on-device use</span>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="eyebrow">VEHICLE INTELLIGENCE</p>
            <h1>Vehicle Overview</h1>
          </div>
          <div className="local-badge">
            <span className="status-dot" /> Local prototype
          </div>
        </header>

        {error && <div className="error-banner">{error}</div>}

        <section className="metric-grid">
          <article className="metric-card">
            <span className="metric-label">BATTERY TEMPERATURE</span>
            <strong>{latest ? `${latest.battery_temp}°C` : "--"}</strong>
            <span className="metric-note">Latest recorded reading</span>
          </article>

          <article className="metric-card">
            <span className="metric-label">FUEL EFFICIENCY</span>
            <strong>{latest ? `${latest.fuel_efficiency} km/L` : "--"}</strong>
            <span className="metric-note">Latest recorded reading</span>
          </article>

          <article className="metric-card">
            <span className="metric-label">BATTERY LEVEL</span>
            <strong>{latest ? `${latest.battery_level}%` : "--"}</strong>
            <span className="metric-note">Latest recorded reading</span>
          </article>

          <article className="metric-card">
            <span className="metric-label">WARNING RECORDS</span>
            <strong>
              {vehicles.filter((v) => v.error_code !== "NONE").length}
            </strong>
            <span className="metric-note">In available sample data</span>
          </article>
        </section>

        <section className="content-grid">
          <div className="panel history-panel">
            <div className="panel-heading">
              <div>
                <h2>Vehicle Data History</h2>
                <p>Stored readings from the local database</p>
              </div>
              <button className="refresh-button" onClick={loadVehicles}>
                ↻ Refresh
              </button>
            </div>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Recorded at</th>
                    <th>Temp.</th>
                    <th>Efficiency</th>
                    <th>Battery</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {vehicles.map((vehicle) => (
                    <tr key={vehicle.id}>
                      <td>{vehicle.recorded_at}</td>
                      <td>{vehicle.battery_temp}°C</td>
                      <td>{vehicle.fuel_efficiency} km/L</td>
                      <td>{vehicle.battery_level}%</td>
                      <td>
                        <span
                          className={
                            vehicle.error_code === "NONE"
                              ? "status-pill normal"
                              : "status-pill warning"
                          }
                        >
                          {vehicle.error_code === "NONE"
                            ? "Normal"
                            : vehicle.error_code}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {vehicles.length === 0 && !error && (
                <p className="empty-state">Loading vehicle data...</p>
              )}
            </div>
            <p className="data-disclaimer">
              Demo dataset only — these are simulated readings, not live
              vehicle sensor measurements.
            </p>
          </div>

          <div className="panel chat-panel">
            <div className="panel-heading">
              <div>
                <h2>Ask VehicleGPT</h2>
                <p>Ask questions in natural language</p>
              </div>
              <span className="ai-chip">✧ Qwen AI</span>
            </div>

            <div className="chat-messages">
              {messages.map((message, index) => (
                <div
                  className={`message ${message.role}`}
                  key={`${message.role}-${index}`}
                >
                  <div className="message-avatar">
                    {message.role === "assistant" ? "V" : "You"}
                  </div>
                  <div className="message-body">
                    <span className="message-author">
                      {message.role === "assistant" ? "VehicleGPT" : "You"}
                    </span>
                    <p>{message.text}</p>
                    {message.mode && (
                      <span className="message-mode">{message.mode}</span>
                    )}
                  </div>
                </div>
              ))}
              {loading && (
                <div className="thinking">VehicleGPT is thinking...</div>
              )}
            </div>

            <div className="suggestion-list">
              {[
                "Why has fuel efficiency decreased?",
                "Summarize battery temperature and warning history.",
              ].map((suggestion) => (
                <button
                  key={suggestion}
                  className="suggestion"
                  onClick={() => setQuestion(suggestion)}
                  disabled={loading}
                >
                  {suggestion}
                </button>
              ))}
            </div>

            <form className="chat-form" onSubmit={sendQuestion}>
              <input
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="Ask about your vehicle..."
                aria-label="Ask VehicleGPT a question"
                disabled={loading}
              />
              <button type="submit" disabled={loading || !question.trim()}>
                {loading ? "..." : "Send ↑"}
              </button>
            </form>
            <p className="chat-footnote">
              Answers are AI-generated from the available demo records.
            </p>
          </div>
        </section>

        <footer>
          VehicleGPT · On-device AI research prototype · No vehicle control
        </footer>
      </main>
    </div>
  );
}

export default App;
