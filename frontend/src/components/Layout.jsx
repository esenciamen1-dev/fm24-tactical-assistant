import React from 'react';
import { Link, useLocation } from 'react-router-dom';

export default function Layout({ children }) {
  const location = useLocation();
  return (
    <div className="app-shell">
      <header className="top-bar">
        <div className="logo">
          <span className="logo-icon">⚽</span>
          <span className="logo-text">FM24 <strong>SCOUT</strong></span>
        </div>
        <nav className="nav-links">
          <Link to="/" className={location.pathname === '/' ? 'active' : ''}>Analizar</Link>
          <Link to="/history" className={location.pathname === '/history' ? 'active' : ''}>Historial</Link>
        </nav>
      </header>
      <main className="main-content">{children}</main>
      <footer className="footer">FM24 Tactical Assistant · Powered by Claude AI</footer>
    </div>
  );
}
