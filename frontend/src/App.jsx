import React, { useEffect, useRef } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { t } from './i18n';
import { AuthProvider, useAuth } from './context/AuthContext';
import { TeamProvider, useTeam } from './context/TeamContext';
import { VERSION } from './version';

import Welcome from './features/auth/Welcome';
import TeacherLogin from './features/auth/TeacherLogin';
import TeacherRegister from './features/auth/TeacherRegister';
import Setup from './features/auth/Setup';
import Express from './features/express/Express';
import TeacherHome from './features/docente/TeacherHome';
import GameAdmin from './features/docente/GameAdmin';
import Scoreboard from './features/docente/Scoreboard';
import Cuenta from './features/docente/Cuenta';
import TeamLogin from './features/equipo/TeamLogin';
import TeamHome from './features/equipo/TeamHome';
import RoundPlay from './features/equipo/RoundPlay';
import TeamScoreboard from './features/equipo/TeamScoreboard';
import BoardPlay from './features/equipo/BoardPlay';
import Navbar from './components/Navbar';
import AvisoConexion from './components/AvisoConexion';
import EDUmindFooter from './components/EDUmindFooter';

const SoloDocente = ({ children }) => {
  const { user } = useAuth();
  return user ? children : <Navigate to="/teacher/login" replace />;
};

const SoloEquipo = ({ children }) => {
  const { team } = useTeam();
  return team ? children : <Navigate to="/team/login" replace />;
};

// Identidad del Sistema Lámina: la barra de los Cinco Mundos, lo primero de la página
const BarraDeMundos = () => (
  <div className="lm-plate-top lm-plate-top--compact" aria-hidden="true">
    <i /><i /><i /><i /><i />
  </div>
);

// Al cambiar de pantalla: el título de la pestaña toma el del encabezado y el foco
// pasa al contenido, para que un lector de pantalla anuncie la pantalla nueva.
function Contenido({ children }) {
  const { pathname } = useLocation();
  const principal = useRef(null);
  const primera = useRef(true);
  useEffect(() => {
    const reloj = setTimeout(() => {
      const titulo = principal.current?.querySelector('h1')?.textContent?.trim();
      document.title = titulo ? `${titulo} · EDUmind Quiz` : 'EDUmind Quiz';
    }, 60);
    if (primera.current) primera.current = false;
    else { principal.current?.focus(); window.scrollTo({ top: 0 }); }
    return () => clearTimeout(reloj);
  }, [pathname]);
  // Único <main> de la página: cada pantalla aporta su h1
  return <main id="contenido" ref={principal} tabIndex={-1}>{children}</main>;
}

// Las pantallas que usa el alumnado (zona de equipo) van en modo EDUmind-Alumno;
// las del docente, en Lámina. Ver docs/DISENO_JUEGO.md, sección 7.
function Marco({ children }) {
  const { pathname } = useLocation();
  const alumno = pathname.startsWith('/team');
  return <div className={alumno ? 'qz-app qz-app--alumno' : 'qz-app'}>{children}</div>;
}

export default function App() {
  return (
    <AuthProvider>
      <TeamProvider>
        <Router>
          <Marco>
            <a className="qz-saltar" href="#contenido">{t('nav.saltar')}</a>
            <BarraDeMundos />
            <Navbar />
            <AvisoConexion />
            <Contenido>
              <Routes>
                <Route path="/" element={<Welcome />} />

                <Route path="/setup" element={<Setup />} />
                <Route path="/express" element={<Express />} />

                <Route path="/teacher/login" element={<TeacherLogin />} />
                <Route path="/teacher/register" element={<TeacherRegister />} />
                <Route path="/teacher/dashboard" element={<SoloDocente><TeacherHome /></SoloDocente>} />
                <Route path="/teacher/account" element={<SoloDocente><Cuenta /></SoloDocente>} />
                <Route path="/teacher/game/:id" element={<SoloDocente><GameAdmin /></SoloDocente>} />
                <Route path="/teacher/game/:id/scoreboard" element={<SoloDocente><Scoreboard /></SoloDocente>} />

                <Route path="/team/login" element={<TeamLogin />} />
                <Route path="/team" element={<SoloEquipo><TeamHome /></SoloEquipo>} />
                <Route path="/team/game" element={<SoloEquipo><RoundPlay /></SoloEquipo>} />
                <Route path="/team/scoreboard" element={<SoloEquipo><TeamScoreboard /></SoloEquipo>} />
                <Route path="/team/board" element={<SoloEquipo><BoardPlay /></SoloEquipo>} />

                {/* Rutas anteriores a la 0.4.0 y direcciones desconocidas */}
                <Route path="/student/dashboard" element={<Navigate to="/team" replace />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </Contenido>
            <EDUmindFooter appName="EDUmind Quiz" version={VERSION} />
          </Marco>
        </Router>
      </TeamProvider>
    </AuthProvider>
  );
}
