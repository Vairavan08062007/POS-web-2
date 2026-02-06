import React, { useState, useEffect } from 'react';
import './Login.css';
import { authService } from '../services/authService';

const KNOWN_KEYS = [
  'title', 'subtitle', 'username_label', 'username_placeholder',
  'password_label', 'password_placeholder', 'login_btn', 'welcome_msg'
];

const Login = ({ onLogin }) => {
  // ========================================
  // STATE MANAGEMENT
  // ========================================
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [content, setContent] = useState({});
  const [loading, setLoading] = useState(true);

  // ========================================
  // FETCH DYNAMIC CONTENT
  // ========================================
  useEffect(() => {
    const loadContent = async () => {
      try {
        // Setup call removed to prevent overwriting DB changes
        // await authService.setup();

        const data = await authService.fetchLoginContent();
        // Backend now returns a simple dictionary {key: value}
        setContent(data);
      } catch (err) {
        console.error("Failed to load content", err);
      } finally {
        setLoading(false);
      }
    };
    loadContent();
  }, []);

  // Helper to get content with fallback
  const getText = (key, fallback) => content[key] || fallback;

  // ========================================
  // LOGIN HANDLER
  // ========================================
  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    // Validation
    if (!username.trim() || !password.trim()) {
      setError('Please enter both username and password');
      return;
    }

    try {
      const data = await authService.login(username, password);

      // Store token
      localStorage.setItem('token', data.access_token);
      localStorage.setItem('role', data.role);

      // Pass role to parent to handle redirection/state update
      onLogin(data.role);

    } catch (err) {
      setError(typeof err === 'string' ? err : 'Login failed. Please check your credentials.');
    }
  };

  if (loading) return <div className="loading">Loading...</div>;

  // ========================================
  // RENDER
  // ========================================
  return (
    <div className="login-wrapper">
      <div className="login-container">
        <div className="login-header">
          <div className="logo-section">
            <div className="logo-icon">📱</div>
            <h1 className="brand-name">BillFlow POS</h1>
          </div>
          <p className="company-name">NPM Tech Solutions</p>
        </div>

        <div className="login-card">
          <h2 className="login-title">{getText('title', 'Welcome Back')}</h2>
          <p className="login-subtitle">{getText('subtitle', 'Sign in to access your dashboard')}</p>

          {error && (
            <div className="error-banner">
              <span className="error-icon">⚠️</span>
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="login-form">
            <div className="input-group">
              <label htmlFor="username">{getText('username_label', 'Username / Email')}</label>
              <input
                type="text"
                id="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder={getText('username_placeholder', 'Enter your username')}
                autoComplete="username"
              />
            </div>

            <div className="input-group">
              <label htmlFor="password">{getText('password_label', 'Password')}</label>
              <input
                type="password"
                id="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={getText('password_placeholder', 'Enter your password')}
                autoComplete="current-password"
              />
            </div>

            <button type="submit" className="login-button">
              {getText('login_btn', 'Sign In')}
            </button>
          </form>

          <div className="demo-credentials">
            <p className="demo-title">{getText('welcome_msg', 'BillFlow POS')}</p>
          </div>

          {/* Dynamic Content Section for unknown keys */}
          <div className="dynamic-content">
            {Object.entries(content).map(([key, value]) => {
              if (KNOWN_KEYS.includes(key)) return null;
              return (
                <div key={key} className={`dynamic-item dynamic-${key}`}>
                  {value}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Login;
