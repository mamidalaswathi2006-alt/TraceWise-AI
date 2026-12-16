
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  LayoutDashboard,
  Server,
  Bug,
  GitBranch,
  BrainCircuit,
  ChartNoAxesCombined,
  Settings,
  Bell,
  Search,
  CircleCheck,
  Clock,
  RefreshCw,
  ChevronRight,
  Menu,
  X,
  Wifi,
  WifiOff,
  Play,
  FileText,
  ShieldCheck,
} from "lucide-react";

import {
  getServices,
  getIncidents,
  getAnomalies,
  getMonitoringHealth,
  getMetrics,
  getDependencies,
  getRootCause,
  getAIHistory,
  getInvestigation,
} from "./api/api";

import "./App.css";

const navigation = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "Services", icon: Server },
  { name: "Incidents", icon: AlertTriangle },
  { name: "Anomalies", icon: Bug },
  { name: "Root Cause Analysis", icon: GitBranch },
  { name: "AI Investigations", icon: BrainCircuit },
  { name: "Monitoring", icon: ChartNoAxesCombined },
];

const asArray = (data) => {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.results)) return data.results;
  if (Array.isArray(data?.value)) return data.value;
  if (Array.isArray(data?.data)) return data.data;
  return [];
};

const formatDate = (value) => {
  if (!value) return "Not available";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Not available" : date.toLocaleString();
};

const statusClass = (status) => {
  const value = String(status || "").toUpperCase();
  if (["UP", "HEALTHY", "RESOLVED", "SUCCESS", "READY"].includes(value)) {
    return "status-good";
  }
  if (["DOWN", "CRITICAL", "FAILED", "ERROR"].includes(value)) {
    return "status-bad";
  }
  if (["DEGRADED", "WARNING", "OPEN", "PENDING"].includes(value)) {
    return "status-warning";
  }
  return "status-neutral";
};

function StatCard({ title, value, description, icon: Icon }) {
  return (
    <div className="stat-card">
      <div className="stat-card-top">
        <span>{title}</span>
        <span className="stat-icon"><Icon size={20} /></span>
      </div>
      <div className="stat-value">{value ?? "—"}</div>
      <p>{description}</p>
    </div>
  );
}

function EmptyState({ message }) {
  return <div className="empty-state">{message}</div>;
}

function DataTable({ headers, children }) {
  return (
    <div className="table-wrapper">
      <table className="data-table">
        <thead>
          <tr>{headers.map((header) => <th key={header}>{header}</th>)}</tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

function App() {
  const [activePage, setActivePage] = useState("Overview");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [services, setServices] = useState([]);
  const [incidents, setIncidents] = useState([]);
  const [metrics, setMetrics] = useState([]);
  const [monitoring, setMonitoring] = useState(null);
  const [dependencies, setDependencies] = useState([]);
  const [anomalies, setAnomalies] = useState([]);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [apiError, setApiError] = useState("");

  const [selectedServiceId, setSelectedServiceId] = useState("3");
  const [traceId, setTraceId] = useState(
    "5ff96b9a4a1403386eaa2461870d521f"
  );

  const [rootCause, setRootCause] = useState(null);
  const [rootCauseLoading, setRootCauseLoading] = useState(false);
  const [rootCauseError, setRootCauseError] = useState("");

  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [historyServiceId, setHistoryServiceId] = useState("3");

  const [investigationResult, setInvestigationResult] = useState(null);
  const [investigationLoading, setInvestigationLoading] = useState(false);
  const [investigationError, setInvestigationError] = useState("");

  const loadDashboard = useCallback(async (showRefresh = false) => {
    if (showRefresh) setRefreshing(true);
    else setLoading(true);

    setApiError("");

    try {
      const results = await Promise.allSettled([
        getServices(),
        getIncidents(),
        getMetrics(),
        getMonitoringHealth(),
        getDependencies(),
      ]);

      const failed = [];

      if (results[0].status === "fulfilled") {
        setServices(asArray(results[0].value.data));
      } else {
        failed.push("services");
      }

      if (results[1].status === "fulfilled") {
        setIncidents(asArray(results[1].value.data));
      } else {
        failed.push("incidents");
      }

      if (results[2].status === "fulfilled") {
        setMetrics(asArray(results[2].value.data));
      } else {
        failed.push("metrics");
      }

      if (results[3].status === "fulfilled") {
        setMonitoring(results[3].value.data);
      } else {
        failed.push("monitoring health");
      }

      if (results[4].status === "fulfilled") {
        setDependencies(asArray(results[4].value.data));
      } else {
        failed.push("dependencies");
      }

      if (failed.length) {
        setApiError(`Some API requests failed: ${failed.join(", ")}.`);
      }
    } catch (error) {
      setApiError(
        error.response?.data?.detail ||
        error.message ||
        "Unable to load dashboard data."
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const serviceHealth = monitoring?.services || [];

  const getServiceStatus = (service) => {
    const health = serviceHealth.find(
      (item) => Number(item.service_id) === Number(service.id)
    );
    return health?.status || service.status || "UNKNOWN";
  };

  const openIncidents = useMemo(
    () => incidents.filter(
      (item) => String(item.status || "").toUpperCase() === "OPEN"
    ),
    [incidents]
  );

  const upServices = services.filter(
    (service) => String(getServiceStatus(service)).toUpperCase() === "UP"
  ).length;

  const latestMetrics = [...metrics]
    .sort((a, b) => new Date(a.checked_at) - new Date(b.checked_at))
    .slice(-12);

  const loadAnomalies = async () => {
    try {
      const results = await Promise.allSettled(
        services.map((service) => getAnomalies(service.id))
      );

      const combined = [];

      results.forEach((result) => {
        if (result.status === "fulfilled") {
          combined.push(...asArray(result.value.data));
        }
      });

      setAnomalies(combined);
    } catch (error) {
      console.error("Anomaly loading failed:", error);
    }
  };

  useEffect(() => {
    if (services.length) loadAnomalies();
  }, [services]);

  const loadRootCause = async () => {
    try {
      setRootCauseLoading(true);
      setRootCauseError("");
      setRootCause(null);

      const response = await getRootCause(
        selectedServiceId,
        traceId.trim() || undefined
      );

      setRootCause(response.data);
    } catch (error) {
      setRootCauseError(
        error.response?.data?.detail ||
        error.message ||
        "Unable to load root cause analysis."
      );
    } finally {
      setRootCauseLoading(false);
    }
  };

  const loadHistory = async (serviceId = historyServiceId) => {
    try {
      setHistoryLoading(true);
      setHistoryError("");
      setHistory([]);
      setInvestigationResult(null);

      const response = await getAIHistory(serviceId);
      setHistory(response.data.history || []);
    } catch (error) {
      setHistoryError(
        error.response?.data?.detail ||
        error.message ||
        "Unable to load investigation history."
      );
    } finally {
      setHistoryLoading(false);
    }
  };

  const generateInvestigation = async () => {
    try {
      setInvestigationLoading(true);
      setInvestigationError("");
      setInvestigationResult(null);

      const response = await getInvestigation(
        historyServiceId,
        traceId.trim() || undefined
      );

      setInvestigationResult(response.data);
      await loadHistory(historyServiceId);
    } catch (error) {
      setInvestigationError(
        error.response?.data?.detail ||
        error.message ||
        "Unable to generate AI investigation."
      );
    } finally {
      setInvestigationLoading(false);
    }
  };

  const renderOverview = () => (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">TRACEWISE AI / DEVELOPER CONSOLE</p>
          <h1>Overview</h1>
          <p>Live information retrieved from your TraceWise backend.</p>
        </div>
        <button
          className="primary-button"
          onClick={() => loadDashboard(true)}
          disabled={refreshing}
        >
          <RefreshCw size={16} className={refreshing ? "spin" : ""} />
          {refreshing ? "Refreshing..." : "Refresh data"}
        </button>
      </div>

      {apiError && <div className="error-banner">{apiError}</div>}

      <section className="content-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">SYSTEM SUMMARY</p>
            <h2>Application health at a glance</h2>
            <p>Current information from your monitoring APIs.</p>
          </div>
        </div>

        <div className="stats-grid">
          <StatCard
            title="Registered Services"
            value={services.length}
            description="Services returned by API"
            icon={Server}
          />
          <StatCard
            title="Services Up"
            value={upServices}
            description={`${Math.max(services.length - upServices, 0)} not currently UP`}
            icon={CircleCheck}
          />
          <StatCard
            title="Open Incidents"
            value={openIncidents.length}
            description="Incidents with OPEN status"
            icon={AlertTriangle}
          />
          <StatCard
            title="Metric Records"
            value={metrics.length}
            description="Records returned by API"
            icon={Activity}
          />
        </div>
      </section>

      <section className="content-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">PERFORMANCE</p>
            <h2>Response Time</h2>
            <p>Recent monitoring measurements</p>
          </div>
        </div>

        {latestMetrics.length ? (
          <div className="response-chart">
            {latestMetrics.map((metric, index) => (
              <div className="chart-column" key={metric.id || index}>
                <div
                  className="chart-bar"
                  style={{
                    height: `${Math.max(
                      5,
                      Math.min(
                        100,
                        (Number(metric.response_time_ms || 0) / 3500) * 100
                      )
                    )}%`,
                  }}
                  title={`${metric.response_time_ms} ms`}
                />
                <span>{formatDate(metric.checked_at).split(",")[1] || ""}</span>
              </div>
            ))}
          </div>
        ) : (
          <EmptyState message="No monitoring measurements available." />
        )}
      </section>

      <div className="two-column-grid">
        <section className="content-section panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">SERVICES</p>
              <h2>Service Health</h2>
              <p>Latest monitoring status</p>
            </div>
            <button className="text-button" onClick={() => setActivePage("Services")}>
              View services <ChevronRight size={15} />
            </button>
          </div>

          {services.length ? services.map((service) => (
            <div className="service-row" key={service.id}>
              <div>
                <strong>{service.name}</strong>
                <p>Service ID: {service.id}</p>
              </div>
              <span className={`status-pill ${statusClass(getServiceStatus(service))}`}>
                {getServiceStatus(service)}
              </span>
            </div>
          )) : <EmptyState message="No services registered." />}
        </section>

        <section className="content-section panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">INCIDENTS</p>
              <h2>Recent Incidents</h2>
              <p>Latest incident records</p>
            </div>
            <button className="text-button" onClick={() => setActivePage("Incidents")}>
              View all <ChevronRight size={15} />
            </button>
          </div>

          {incidents.length ? incidents.slice(0, 5).map((incident) => (
            <div className="incident-row" key={incident.id}>
              <div>
                <strong>{incident.service_name || `Service ${incident.service_id}`}</strong>
                <p>Incident #{incident.id}</p>
              </div>
              <span className={`status-pill ${statusClass(incident.status)}`}>
                {incident.status}
              </span>
            </div>
          )) : <EmptyState message="No incident records found." />}
        </section>
      </div>
    </>
  );

  const renderServices = () => (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">APPLICATION COMPONENTS</p>
          <h1>Services</h1>
          <p>Registered microservices and their current health.</p>
        </div>
        <button className="primary-button" onClick={() => loadDashboard(true)}>
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      <section className="content-section panel">
        <h2>Registered Services</h2>
        {services.length ? (
          <DataTable headers={["Service", "ID", "Status", "Details"]}>
            {services.map((service) => (
              <tr key={service.id}>
                <td><strong>{service.name}</strong></td>
                <td>{service.id}</td>
                <td>
                  <span className={`status-pill ${statusClass(getServiceStatus(service))}`}>
                    {getServiceStatus(service)}
                  </span>
                </td>
                <td>{service.description || "Registered service"}</td>
              </tr>
            ))}
          </DataTable>
        ) : <EmptyState message="No registered services found." />}
      </section>
    </>
  );

  const renderIncidents = () => (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">FAILURE MANAGEMENT</p>
          <h1>Incidents</h1>
          <p>Historical and currently open service incidents.</p>
        </div>
        <button className="primary-button" onClick={() => loadDashboard(true)}>
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      <section className="content-section panel">
        <div className="stats-grid compact-stats">
          <StatCard title="Total Incidents" value={incidents.length} description="All returned records" icon={AlertTriangle} />
          <StatCard title="Open" value={openIncidents.length} description="Currently open" icon={Clock} />
          <StatCard title="Resolved" value={incidents.filter((item) => String(item.status).toUpperCase() === "RESOLVED").length} description="Resolved records" icon={ShieldCheck} />
        </div>

        {incidents.length ? (
          <DataTable headers={["Incident", "Service", "Status", "Started"]}>
            {incidents.map((incident) => (
              <tr key={incident.id}>
                <td>#{incident.id}</td>
                <td>{incident.service_name || `Service ${incident.service_id}`}</td>
                <td>
                  <span className={`status-pill ${statusClass(incident.status)}`}>
                    {incident.status}
                  </span>
                </td>
                <td>{formatDate(incident.started_at || incident.created_at)}</td>
              </tr>
            ))}
          </DataTable>
        ) : <EmptyState message="No incident records found." />}
      </section>
    </>
  );

  const renderAnomalies = () => {
  const detectedAnomalies = anomalies
    .filter((item) => item.is_anomaly)
    .sort(
      (a, b) =>
        new Date(b.checked_at) - new Date(a.checked_at)
    );

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">MACHINE LEARNING DETECTION</p>
          <h1>Anomalies</h1>
          <p>
            Unusual monitoring measurements detected by the anomaly engine.
          </p>
        </div>

        <button className="primary-button" onClick={loadAnomalies}>
          <RefreshCw size={16} /> Refresh anomalies
        </button>
      </div>

      <section className="content-section panel">
        <div className="section-heading">
          <div>
            <h2>Detected Anomalies</h2>
            <p>
              {detectedAnomalies.length} detected anomalies across{" "}
              {anomalies.length.toLocaleString()} monitoring records.
            </p>
          </div>
        </div>

        {detectedAnomalies.length > 0 ? (
          <DataTable
            headers={[
              "Service",
              "Status",
              "Response Time",
              "Detected At",
            ]}
          >
            {detectedAnomalies.map((item, index) => (
              <tr key={item.metric_id || index}>
                <td>{item.service_name}</td>
                <td>{item.status}</td>
                <td>{item.response_time_ms} ms</td>
                <td>{formatDate(item.checked_at)}</td>
              </tr>
            ))}
          </DataTable>
        ) : (
          <EmptyState message="No detected anomalies were found." />
        )}
      </section>
    </>
  );
};

  const renderRootCause = () => (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">INTELLIGENT DIAGNOSIS</p>
          <h1>Root Cause Analysis</h1>
          <p>Investigate service failures using telemetry and dependency evidence.</p>
        </div>
      </div>

      <section className="content-section panel">
        <h2>Start an investigation</h2>

        <div className="form-grid">
          <label>
            Service
            <select value={selectedServiceId} onChange={(event) => setSelectedServiceId(event.target.value)}>
              {services.map((service) => (
                <option key={service.id} value={service.id}>
                  {service.name} (ID: {service.id})
                </option>
              ))}
            </select>
          </label>

          <label>
            Jaeger Trace ID (optional)
            <input value={traceId} onChange={(event) => setTraceId(event.target.value)} placeholder="Enter a trace ID" />
          </label>
        </div>

        <button className="primary-button" onClick={loadRootCause} disabled={rootCauseLoading || !selectedServiceId}>
          <Search size={16} />
          {rootCauseLoading ? "Analyzing..." : "Analyze root cause"}
        </button>

        {rootCauseError && <div className="error-banner">{rootCauseError}</div>}

        {rootCause && (
          <div className="result-card">
            <h3>Diagnosis: {rootCause.diagnosis || "Not available"}</h3>
            <p>Investigated service: {rootCause.investigated_service?.name || "Unknown"}</p>
            <p>Heuristic confidence score: {rootCause.confidence_score ?? "—"}/100</p>
            <p>{rootCause.confidence_type || "This score is an evidence score, not a probability."}</p>

            <h3>Suspected causes</h3>
            {rootCause.suspected_causes?.length ? rootCause.suspected_causes.map((cause, index) => (
              <div className="history-card" key={cause.service_id || index}>
                <strong>{cause.service_name}</strong>
                <p>Evidence score: {cause.confidence_score}</p>
                <ul>
                  {(cause.evidence || []).map((evidence, evidenceIndex) => (
                    <li key={evidenceIndex}>{typeof evidence === "string" ? evidence : JSON.stringify(evidence)}</li>
                  ))}
                </ul>
              </div>
            )) : <p>No suspected causes returned.</p>}

            {rootCause.trace_analysis && (
              <>
                <h3>Trace analysis</h3>
                <pre>{JSON.stringify(rootCause.trace_analysis, null, 2)}</pre>
              </>
            )}
          </div>
        )}
      </section>
    </>
  );

  const renderAIInvestigations = () => (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">GEMINI AI / INVESTIGATION REPORTS</p>
          <h1>AI Investigations</h1>
          <p>Generate evidence-based incident explanations and view saved reports.</p>
        </div>
      </div>

      <section className="content-section panel">
        <h2>Investigation controls</h2>

        <div className="form-grid">
          <label>
            Service
            <select value={historyServiceId} onChange={(event) => setHistoryServiceId(event.target.value)}>
              {services.map((service) => (
                <option key={service.id} value={service.id}>
                  {service.name} (ID: {service.id})
                </option>
              ))}
            </select>
          </label>

          <label>
            Jaeger Trace ID (optional)
            <input value={traceId} onChange={(event) => setTraceId(event.target.value)} placeholder="Enter trace ID" />
          </label>
        </div>

        <div className="button-group">
          <button
            className="primary-button"
            onClick={() => loadHistory(historyServiceId)}
            disabled={historyLoading}
          >
            <FileText size={16} />
            {historyLoading ? "Loading..." : "Load investigation history"}
          </button>

          <button
            className="secondary-button"
            onClick={generateInvestigation}
            disabled={investigationLoading || !historyServiceId}
          >
            <BrainCircuit size={16} />
            {investigationLoading ? "Generating report..." : "Generate AI investigation"}
          </button>
        </div>

        {historyError && <div className="error-banner">{historyError}</div>}
        {investigationError && <div className="error-banner">{investigationError}</div>}

        {investigationResult && (
          <div className="result-card">
            <h3>Investigation generated successfully</h3>
            <p>Investigation ID: {investigationResult.investigation_id ?? "Saved"}</p>
            <pre>{investigationResult.ai_report || JSON.stringify(investigationResult, null, 2)}</pre>
          </div>
        )}
      </section>

      <section className="content-section panel">
        <div className="section-heading">
          <div>
            <p className="eyebrow">SAVED REPORTS</p>
            <h2>Investigation History</h2>
            <p>{history.length} saved reports loaded.</p>
          </div>
        </div>

        {historyLoading && <p>Loading investigation history...</p>}

        {historyError && <p className="error-text">{historyError}</p>}

        {!historyLoading && !historyError && history.length === 0 && (
          <EmptyState message="Click Load investigation history to retrieve saved reports." />
        )}

        {history.map((item) => (
          <article key={item.id} className="history-card investigation-history-item">
            <div className="history-card-heading">
              <div>
                <h3>Investigation #{item.id}</h3>
                <p>Incident ID: {item.incident_id ?? "Trace-based investigation"}</p>
                <p>Created: {formatDate(item.created_at)}</p>
              </div>
              <span className="status-pill status-good">SAVED</span>
            </div>
            <pre>{item.ai_report}</pre>
          </article>
        ))}
      </section>
    </>
  );

  const renderMonitoring = () => (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">OBSERVABILITY</p>
          <h1>Monitoring</h1>
          <p>Service health, metrics and dependency information.</p>
        </div>
        <button className="primary-button" onClick={() => loadDashboard(true)}>
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      <section className="content-section panel">
        <h2>Monitoring Health</h2>
        {monitoring ? (
          <>
            <p>Total monitored services: {monitoring.total_services ?? serviceHealth.length}</p>
            {serviceHealth.map((service) => (
              <div className="service-row" key={service.service_id}>
                <div>
                  <strong>{service.service_name}</strong>
                  <p>Service ID: {service.service_id}</p>
                  <p>HTTP status code: {service.status_code ?? "—"}</p>
                </div>
                <span className={`status-pill ${statusClass(service.status)}`}>{service.status}</span>
              </div>
            ))}
          </>
        ) : <EmptyState message="Monitoring health information unavailable." />}
      </section>

      <section className="content-section panel">
        <h2>Recent Metrics</h2>
        {metrics.length ? (
          <DataTable headers={["Service", "Status", "HTTP Code", "Response Time", "Checked At"]}>
            {metrics.slice(0, 50).map((metric, index) => (
              <tr key={metric.id || index}>
                <td>{metric.service_name}</td>
                <td>{metric.status}</td>
                <td>{metric.status_code ?? "—"}</td>
                <td>{metric.response_time_ms} ms</td>
                <td>{formatDate(metric.checked_at)}</td>
              </tr>
            ))}
          </DataTable>
        ) : <EmptyState message="No metrics available." />}
      </section>

      <section className="content-section panel">
        <h2>Service Dependencies</h2>
        {dependencies.length ? (
          <DataTable headers={["Caller Service ID", "Dependency Service ID", "Relationship"]}>
            {dependencies.map((dependency) => (
              <tr key={dependency.id}>
                <td>{dependency.caller_service_id}</td>
                <td>{dependency.dependency_service_id}</td>
                <td>{dependency.caller_service_id} → {dependency.dependency_service_id}</td>
              </tr>
            ))}
          </DataTable>
        ) : <EmptyState message="No service dependencies registered." />}
        <p className="helper-text">
          Dependency records are displayed as returned by the backend, including any circular relationships.
        </p>
      </section>
    </>
  );

  const renderPage = () => {
    switch (activePage) {
      case "Services": return renderServices();
      case "Incidents": return renderIncidents();
      case "Anomalies": return renderAnomalies();
      case "Root Cause Analysis": return renderRootCause();
      case "AI Investigations": return renderAIInvestigations();
      case "Monitoring": return renderMonitoring();
      default: return renderOverview();
    }
  };

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileMenuOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark">TW</div>
          <div>
            <strong>TraceWise AI</strong>
            <span>INTELLIGENT OBSERVABILITY</span>
          </div>
          <button className="mobile-close" onClick={() => setMobileMenuOpen(false)} aria-label="Close menu">
            <X size={20} />
          </button>
        </div>

        <p className="sidebar-label">WORKSPACE</p>

        <nav className="sidebar-nav">
          {navigation.map(({ name, icon: Icon }) => (
            <button
              key={name}
              className={`nav-item ${activePage === name ? "active" : ""}`}
              onClick={() => {
                setActivePage(name);
                setMobileMenuOpen(false);
              }}
            >
              <Icon size={18} />
              <span>{name}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="connection-dot" />
          <div>
            <strong>Backend reachable</strong>
            <span>TraceWise API</span>
          </div>
        </div>
      </aside>

      {mobileMenuOpen && (
        <button className="mobile-overlay" onClick={() => setMobileMenuOpen(false)} aria-label="Close navigation" />
      )}

      <main className="main-area">
        <header className="topbar">
          <button className="mobile-menu-button" onClick={() => setMobileMenuOpen(true)} aria-label="Open menu">
            <Menu size={21} />
          </button>

          <div className="topbar-title">
            <span>TraceWise AI</span>
            <ChevronRight size={15} />
            <strong>{activePage}</strong>
          </div>

          <div className="topbar-actions">
            <span className="api-indicator">
              <span className="connection-dot" /> API connection
            </span>
            <button className="icon-button" title="Notifications"><Bell size={18} /></button>
            <button className="icon-button" title="Settings"><Settings size={18} /></button>
          </div>
        </header>

        <div className="page-content">
          {loading ? (
            <div className="loading-state">
              <RefreshCw size={25} className="spin" />
              <p>Loading TraceWise dashboard...</p>
            </div>
          ) : renderPage()}
        </div>

        <footer className="app-footer">
          <span>TraceWise AI · Developer Console</span>
          <span>Intelligent Observability Workspace</span>
        </footer>
      </main>
    </div>
  );
}

export default App;
