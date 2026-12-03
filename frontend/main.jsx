// Punto de entrada: monta la aplicación y la envuelve en un límite de errores con mensaje en castellano.
import React from 'react';
import {createRoot} from 'react-dom/client';
import App from './App.jsx';
import ErrorBoundary from './ErrorBoundary.jsx';
import './style.css';
import './workspace.css';

createRoot(document.getElementById('root')).render(<React.StrictMode><ErrorBoundary><App /></ErrorBoundary></React.StrictMode>);
