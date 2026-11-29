import React from 'react';
import { createRoot } from 'react-dom/client';
import App, { AuthPage } from './ui.jsx';
import './style.css';
const path = window.location.pathname.replace(/\/$/, '');
const params = new URLSearchParams(window.location.search);
if (path === '/worker-login') {
  params.set('role', 'worker');
  window.history.replaceState({}, '', `/login?${params.toString()}`);
}
const isAuthPage = path === '/login' || path === '/worker-login';
const page = isAuthPage ? <AuthPage initialRole={params.get('role') === 'worker' ? 'worker' : 'user'} /> : <App />;
createRoot(document.getElementById('root')).render(<React.StrictMode>{page}</React.StrictMode>);
