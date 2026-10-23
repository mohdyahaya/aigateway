
import { useEffect, useState } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8000";

function App() {
  const [backendStatus, setBackendStatus] = useState("Checking...");
  const [models, setModels] = useState([]);
  const [selectedModel, setSelectedModel] = useState("");
  const [message, setMessage] = useState("");
  const [reply, setReply] = useState("");
  const [chatError, setChatError] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [providers, setProviders] = useState([]);
  const [token, setToken] = useState("");
  const [customer, setCustomer] = useState(null);
  const [authMode, setAuthMode] = useState("login");
  const [authEmail, setAuthEmail] = useState("");
  const [authPassword, setAuthPassword] = useState("");
  const [authError, setAuthError] = useState("");
  const [authLoading, setAuthLoading] = useState(false);
  const [usage, setUsage] = useState(null);
  const [usageError, setUsageError] = useState("");
  const [usageLoading, setUsageLoading] = useState(false);

  useEffect(() => {

  async function loadUsage(accessToken = token) {
    if (!accessToken) {
      setUsage(null);
      return;
    }

    setUsageLoading(true);
    setUsageError("");

    try {
      const response = await fetch(`${API_URL}/api/usage/summary`, {
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
      });

      const data = await response.json();

      if (response.status === 401) {
        handleLogout();
        setAuthError("Your session expired. Please log in again.");
        return;
      }

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to load usage statistics."
        );
      }

      setUsage(data);
    } catch (err) {
      setUsageError(
        err.message || "Unable to load usage statistics."
      );
    } finally {
      setUsageLoading(false);
    }
  }

  async function loadGateway() {

  async function loadUsage(accessToken = token) {
    if (!accessToken) {
      setUsage(null);
      return;
    }

    setUsageLoading(true);
    setUsageError("");

    try {
      const response = await fetch(`${API_URL}/api/usage/summary`, {
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
      });

      const data = await response.json();

      if (response.status === 401) {
        handleLogout();
        setAuthError("Your session expired. Please log in again.");
        return;
      }

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to load usage statistics."
        );
      }

      setUsage(data);
    } catch (err) {
      setUsageError(
        err.message || "Unable to load usage statistics."
      );
    } finally {
      setUsageLoading(false);
    }
  }

      try {
        const healthResponse = await fetch(`${API_URL}/api/health`);

        if (!healthResponse.ok) {
          throw new Error("Backend health check failed.");
        }

        const health = await healthResponse.json();

        setBackendStatus(
          health.status === "healthy" ? "Connected" : "Unavailable"
        );

        const modelsResponse = await fetch(`${API_URL}/api/models`);

        if (!modelsResponse.ok) {
          throw new Error("Unable to load available models.");
        }

        const data = await modelsResponse.json();

        setModels(data.models);

        if (data.models.length > 0) {
          setSelectedModel(data.models[0].id);
        }

        setError("");
      } catch (err) {
        setBackendStatus("Disconnected");
        setError(err.message || "Unable to connect to the backend.");
      }
    }

    loadGateway();
  }, []);


  async function sendMessage(event) {
    event.preventDefault();

    if (!token || !message.trim() || !selectedModel || loading) {
      return;
    }

    const model = models.find((item) => item.id === selectedModel);

    if (!model || model.provider !== "mock") {
      setChatError("Please select an available mock development model.");
      return;
    }

    setLoading(true);
    setChatError("");
    setReply("");

    try {
      const response = await fetch(`${API_URL}/api/gateway/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          message: message.trim(),
          provider: "mock",
          model: model.id,
          access_mode: "development",
        }),
      });

      const data = await response.json();

      if (response.status === 401) {
        handleLogout();
        setAuthError("Your session expired. Please log in again.");
        return;
      }

      if (!response.ok) {
        throw new Error(
          data.detail || "The request could not be completed."
        );
      }

      setReply(
        typeof data.response === "string"
          ? data.response
          : data.response?.reply || "No response was returned."
      );
            await loadUsage();
    } catch (err) {
      setChatError(err.message || "Unable to contact the backend.");
    } finally {
      setLoading(false);
    }
  }

  async function handleAuth(event) {
    event.preventDefault();

    if (authLoading) return;

    setAuthLoading(true);
    setAuthError("");

    try {
      const isRegistering = authMode === "register";

      const endpoint = isRegistering
        ? "/api/auth/register"
        : "/api/auth/login";

      const response = await fetch(`${API_URL}${endpoint}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          email: authEmail.trim(),
          password: authPassword,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Authentication failed. Please try again."
        );
      }

      if (isRegistering) {
        setAuthMode("login");
        setAuthPassword("");
        setAuthError(
          "Account created successfully. Please log in."
        );
        return;
      }

      const accessToken = data.access_token;

      if (!accessToken) {
        throw new Error("The server did not return an access token.");
      }

      const accountResponse = await fetch(`${API_URL}/api/auth/me`, {
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
      });

      const accountData = await accountResponse.json();

      if (!accountResponse.ok) {
        throw new Error(
          accountData.detail || "Unable to verify your account."
        );
      }

      setToken(accessToken);
      setCustomer(accountData);
      setAuthPassword("");
      setAuthError("");
      await loadUsage(accessToken);

    } catch (err) {
      setAuthError(err.message || "Unable to connect to the backend.");
    } finally {
      setAuthLoading(false);
    }
  }

  function handleLogout() {
    setToken("");
    setCustomer(null);
    setUsage(null);
    setUsageError("");
    setAuthPassword("");
    setMessage("");
    setReply("");
    setChatError("");
    setAuthMode("login");
  }

  async function loadUsage(accessToken = token) {
    if (!accessToken) {
      setUsage(null);
      return;
    }

    setUsageLoading(true);
    setUsageError("");

    try {
      const response = await fetch(`${API_URL}/api/usage/summary`, {
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
      });

      const data = await response.json();

      if (response.status === 401) {
        handleLogout();
        setAuthError("Your session expired. Please log in again.");
        return;
      }

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to load usage statistics."
        );
      }

      setUsage(data);
    } catch (err) {
      setUsageError(
        err.message || "Unable to load usage statistics."
      );
    } finally {
      setUsageLoading(false);
    }
  }

  useEffect(() => {
    async function loadGateway() {
      try {
        const healthResponse = await fetch(`${API_URL}/api/health`);

        if (!healthResponse.ok) {
          throw new Error("Backend health check failed.");
        }

        const health = await healthResponse.json();

        setBackendStatus(
          health.status === "healthy" ? "Connected" : "Unavailable"
        );

        const modelsResponse = await fetch(`${API_URL}/api/models`);

        if (!modelsResponse.ok) {
          throw new Error("Unable to load available models.");
        }

        const data = await modelsResponse.json();

        setModels(data.models);

        if (data.models.length > 0) {
          setSelectedModel(data.models[0].id);
        }

        setError("");
      } catch (err) {
        setBackendStatus("Disconnected");
        setError(err.message || "Unable to connect to the backend.");
      }
    }

    loadGateway();
  }, []);

  return (
    <>
      {!customer ? (
        <div className="auth-page">
          <div className="auth-card">
            <div className="auth-brand">
              <div className="brand-icon">O</div>
              <div>
                <h1>Opada</h1>
                <p>AI Gateway</p>
              </div>
            </div>

            <h2>
              {authMode === "register"
                ? "Create your account"
                : "Welcome back"}
            </h2>

            <p className="auth-subtitle">
              {authMode === "register"
                ? "Create an account to access your AI gateway."
                : "Sign in to access your AI gateway dashboard."}
            </p>

            <form className="auth-form" onSubmit={handleAuth}>
              <label htmlFor="auth-email">Email address</label>
              <input
                id="auth-email"
                type="email"
                value={authEmail}
                onChange={(event) => setAuthEmail(event.target.value)}
                placeholder="you@example.com"
                autoComplete="email"
                required
              />

              <label htmlFor="auth-password">Password</label>
              <input
                id="auth-password"
                type="password"
                value={authPassword}
                onChange={(event) => setAuthPassword(event.target.value)}
                placeholder={
                  authMode === "register"
                    ? "At least 12 characters"
                    : "Enter your password"
                }
                autoComplete={
                  authMode === "register"
                    ? "new-password"
                    : "current-password"
                }
                minLength={authMode === "register" ? 12 : 1}
                maxLength={128}
                required
              />

              {authError && (
                <div className="auth-message" role="status">
                  {authError}
                </div>
              )}

              <button
                type="submit"
                className="auth-submit"
                disabled={authLoading}
              >
                {authLoading
                  ? "Please wait..."
                  : authMode === "register"
                    ? "Create account"
                    : "Sign in"}
              </button>
            </form>

            <p className="auth-switch">
              {authMode === "register"
                ? "Already have an account?"
                : "New to Opada AI Gateway?"}{" "}
              <button
                type="button"
                onClick={() => {
                  setAuthMode(
                    authMode === "register" ? "login" : "register"
                  );
                  setAuthError("");
                }}
              >
                {authMode === "register" ? "Sign in" : "Create account"}
              </button>
            </p>

            <p className="auth-footnote">
              Development environment · Mock AI only
            </p>
          </div>
        </div>
      ) : (
        <div className="app">

      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">O</div>
          <div>
            <h2>Opada</h2>
            <span>AI Gateway</span>
          </div>
        </div>

        <nav className="navigation">
          <a href="#overview" className="nav-link active">
            <span>▦</span> Overview
          </a>
          <a href="#models" className="nav-link">
            <span>◇</span> AI Models
          </a>
          <a href="#playground" className="nav-link">
            <span>✳</span> Chat Playground
          </a>
        </nav>

        <div className="sidebar-footer">
          <span className="status-dot"></span>
          Local development
        </div>
      </aside>

      <main className="main-content" id="overview">
        <header className="topbar">
  <div>
    <p className="eyebrow">OPADA TECHNOLOGY</p>
    <h1>AI Gateway Dashboard</h1>
    <p className="subtitle">
      Manage and test your AI integrations from one place.
    </p>
  </div>

  <div className="topbar-actions">
    <div className="connection-badge">
      <span
        className={`status-dot ${
          backendStatus === "Connected" ? "" : "offline"
        }`}
      ></span>
      Backend {backendStatus}
    </div>

    <div className="account-controls">
      <span className="account-email">
        {customer?.email || "Signed in"}
      </span>
      <button
        type="button"
        className="logout-button"
        onClick={handleLogout}
      >
        Sign out
      </button>
    </div>
  </div>
</header>

        {error && <div className="error-message">{error}</div>}

        <section className="welcome-card">
          <div>
            <span className="welcome-label">YOUR AI WORKSPACE</span>
            <h2>One gateway. Multiple AI models.</h2>
            <p>
              Build, connect and test AI integrations through
              your Opada AI Gateway.
            </p>
          </div>
          <div className="welcome-symbol">✳</div>
        </section>

        <section className="stats-grid">
          <div className="stat-card">
            <p>Models loaded from API</p>
            <h3>{models.length}</h3>
            <span>Retrieved from your backend</span>
          </div>

          <div className="stat-card">
            <p>Live providers</p>
            <h3>0</h3>
            <span>No external provider connected</span>
          </div>

          <div className="stat-card">
            <p>Development mode</p>
            <h3>Mock</h3>
            <span>No paid AI calls are made</span>
          </div>
        </section>


        <section className="usage-section">
          <div className="section-heading">
            <div>
              <p className="eyebrow">API ACTIVITY</p>
              <h2>Usage Overview</h2>
              <p className="subtitle">
                Track your requests and recent model activity.
              </p>
            </div>
            <button
              type="button"
              className="logout-button"
              onClick={() => loadUsage()}
              disabled={usageLoading}
            >
              {usageLoading ? "Refreshing..." : "Refresh usage"}
            </button>
          </div>

          {usageError && (
            <div className="error-message" role="alert">
              {usageError}
            </div>
          )}

          <div className="stats-grid usage-stats-grid">
            <div className="stat-card">
              <p>Total requests</p>
              <h3>{usage ? usage.total_requests : "—"}</h3>
              <span>Requests recorded for your account</span>
            </div>

            <div className="stat-card">
              <p>Successful requests</p>
              <h3>{usage ? usage.successful_requests : "—"}</h3>
              <span>Requests completed successfully</span>
            </div>

            <div className="stat-card">
              <p>Failed requests</p>
              <h3>{usage ? usage.failed_requests : "—"}</h3>
              <span>Requests recorded as failures</span>
            </div>
          </div>

          <div className="usage-activity-card">
            <div className="section-heading">
              <h3>Recent Activity</h3>
              {usage && (
                <span className="activity-count">
                  {usage.recent_activity.length} recent records
                </span>
              )}
            </div>

            {usageLoading && !usage ? (
              <p className="empty-state">Loading usage activity...</p>
            ) : usage && usage.recent_activity.length > 0 ? (
              <div className="usage-table-wrapper">
                <table className="usage-table">
                  <thead>
                    <tr>
                      <th>Provider</th>
                      <th>Model</th>
                      <th>Status</th>
                      <th>Time</th>
                    </tr>
                  </thead>
                  <tbody>
                    {usage.recent_activity.map((record) => (
                      <tr key={record.id}>
                        <td>{record.provider}</td>
                        <td>{record.model}</td>
                        <td>
                          <span
                            className={`usage-status ${
                              record.success ? "success" : "failure"
                            }`}
                          >
                            {record.success
                              ? "Success"
                              : "Failed"}
                            {record.status_code
                              ? ` · ${record.status_code}`
                              : ""}
                          </span>
                        </td>
                        <td>
                          {record.created_at
                            ? new Date(record.created_at).toLocaleString()
                            : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="empty-state">
                {usage
                  ? "No requests recorded yet. Send a message in the Chat Playground to get started."
                  : "Usage data will appear here after it loads."}
              </p>
            )}
          </div>
        </section>


<section className="provider-status-section">
  <div className="section-heading">
    <div>
      <h2>AI Provider Connections</h2>
      <p>Manage and monitor your AI provider configuration.</p>
    </div>
    <span className="environment-badge">DEVELOPMENT</span>
  </div>

  <div className="provider-status-grid">
    {providers.map((provider) => (
      <div className="provider-status-card" key={provider.id}>
        <div className="provider-status-top">
          <h3>{provider.name}</h3>
          <span
            className={
              provider.configured
                ? "status-indicator configured"
                : "status-indicator not-configured"
            }
          >
            {provider.configured
              ? "Key configured"
              : "Not configured"}
          </span>
        </div>

        <p>
          {provider.configured
            ? "Credentials detected in backend configuration."
            : "Add credentials when you're ready to connect this provider."}
        </p>

        <div className="provider-model-status">
          Model integration:{" "}
          {provider.models_ready ? "Ready" : "Not yet integrated"}
        </div>
      </div>
    ))}
  </div>
</section>

        <section className="models-section" id="models">
          <div className="section-heading">
            <div>
              <h2>Available Models</h2>
              <p>This list is loaded from the backend.</p>
            </div>
            <span className="coming-soon">Development</span>
          </div>

          <div className="provider-grid">
            {models.map((model) => (
              <article className="provider-card" key={model.id}>
                <div className="provider-icon openai">O</div>
                <h3>{model.name}</h3>
                <p>{model.description}</p>
                <span className="mock-label">MOCK MODEL</span>
              </article>
            ))}

            {models.length === 0 && !error && (
              <p>Loading available models...</p>
            )}
          </div>
        </section>

        <section className="playground" id="playground">
          <div className="section-heading">
            <div>
              <h2>Chat Playground</h2>
              <p>Test a model through your gateway.</p>
            </div>
            <span className="mock-label">MOCK MODE</span>
          </div>

          <form className="chat-form" onSubmit={sendMessage}>
            <label htmlFor="model-select">Select a model</label>
            <select
              id="model-select"
              value={selectedModel}
              onChange={(event) => setSelectedModel(event.target.value)}
              disabled={models.length === 0 || loading}
            >
              {models.map((model) => (
                <option key={model.id} value={model.id}>
                  {model.name}
                </option>
              ))}
            </select>

            <label htmlFor="chat-message">Your message</label>
            <textarea
              id="chat-message"
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              placeholder="Type a test message..."
              rows={4}
              maxLength={4000}
              required
            />

            <div className="chat-actions">
              <span>{message.length}/4000 characters</span>
              <button
                type="submit"
                className="send-button"
                disabled={loading || !message.trim() || !selectedModel}
              >
                {loading ? "Sending..." : "Send message"}
              </button>
            </div>
          </form>

          {chatError && (
            <div className="error-message">{chatError}</div>
          )}

          {reply && (
            <div className="reply-card" aria-live="polite">
              <div className="reply-heading">
                <strong>Gateway response</strong>
                <span className="mock-label">SIMULATED</span>
              </div>
              <p>{reply}</p>
              <span className="reply-note">
                No external AI provider was contacted.
              </span>
            </div>
          )}
        </section>

        <footer className="footer">
          <span>Opada AI Gateway</span>
          <span>Version 0.2.0 · Development</span>
        </footer>
      </main>
            </div>
      )}
    </>
  );
}

export default App;
