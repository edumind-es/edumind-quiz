import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import './quiz.css'
import './alumno.css'
import App from './App.jsx'

// La app se guarda en el navegador para abrir sin conexión (solo en la versión compilada)
if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => { navigator.serviceWorker.register('/sw.js').catch(() => { /* sin copia local: la app funciona igual con red */ }) })
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
