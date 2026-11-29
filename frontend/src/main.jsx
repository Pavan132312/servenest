import React from 'react';
import { createRoot } from 'react-dom/client';
import App from './ui.jsx';
import { AuthPage } from './ui.jsx';
import './style.css';
const path = window.location.pathname.replace(/\/$/, '');
const page = path === '/login' ? <AuthPage role="user" /> : path === '/worker-login' ? <AuthPage role="worker" /> : <App />;
createRoot(document.getElementById('root')).render(<React.StrictMode>{page}</React.StrictMode>);
