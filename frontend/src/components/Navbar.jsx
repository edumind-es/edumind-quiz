import React, { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useTeam } from '../context/TeamContext';
import { t, idioma, cambiarIdioma, IDIOMAS } from '../i18n';
import { vaciarLoDelEquipo } from '../bandeja';

// Barra superior. Las dos sesiones (docente y equipo) pueden convivir en el
// navegador: se muestra la que corresponde a la zona en la que se está.
// Movimiento reducido (EDUmind-Alumno): botón visible además de la preferencia del sistema.
// Se recuerda en este navegador si se puede.
function leerMovimiento() {
    try { return localStorage.getItem('movimiento') === 'reducido'; } catch { return false; }
}
function aplicarMovimiento(reducido) {
    if (reducido) document.documentElement.dataset.movimiento = 'reducido';
    else delete document.documentElement.dataset.movimiento;
}
aplicarMovimiento(leerMovimiento());

function BotonMovimiento() {
    const [reducido, setReducido] = useState(leerMovimiento);
    const cambiar = () => {
        const nuevo = !reducido;
        setReducido(nuevo);
        aplicarMovimiento(nuevo);
        try { localStorage.setItem('movimiento', nuevo ? 'reducido' : 'normal'); } catch { /* solo esta vez */ }
    };
    return <button type="button" className="lm-btn-ghost qz-mini" aria-pressed={reducido} onClick={cambiar}>{t('nav.menosMovimiento')}</button>;
}

export default function Navbar() {
    const { user, logout } = useAuth();
    const { team, logoutTeam } = useTeam();
    const { pathname } = useLocation();

    const zonaEquipo = pathname.startsWith('/team');
    const zonaDocente = pathname.startsWith('/teacher');
    const salirEquipo = () => { vaciarLoDelEquipo(team.id); logoutTeam(); };
    const sesion = zonaEquipo ? (team && { nombre: team.name, salir: salirEquipo })
        : zonaDocente ? (user && { nombre: user.name, salir: logout, cuenta: '/teacher/account' })
            : null;

    const salir = () => {
        // Se cierra la sesión y se carga la portada desde cero: así no queda en
        // memoria nada de lo que se estaba viendo (importa en ordenadores compartidos)
        sesion.salir();
        window.location.assign('/');
    };

    return (
        <nav className="qz-barra" aria-label={t('nav.principal')}>
            <Link to="/" className="qz-barra__marca">
                <img src="/logo.png" alt="" />
                <span>EDUmind Quiz</span>
            </Link>
            <div className="qz-barra__lado">
                {zonaEquipo && <BotonMovimiento />}
                <label className="qz-idioma">
                    <span className="qz-solo-lector">{t('nav.idioma')}</span>
                    {/* Cada idioma se anuncia en su propia lengua (atributo lang) */}
                    <select className="lm-select qz-mini" value={idioma} onChange={(e) => cambiarIdioma(e.target.value)}>
                        {IDIOMAS.map((i) => (
                            <option key={i.codigo} value={i.codigo} lang={i.codigo}>{i.nombre}{i.revision ? ` (${t('nav.enRevision')})` : ''}</option>
                        ))}
                    </select>
                </label>
                {sesion ? (
                    <>
                        {sesion.cuenta
                            ? <Link to={sesion.cuenta} title={t('nav.miCuenta')}>{sesion.nombre}<span className="qz-solo-lector"> — {t('nav.miCuenta')}</span></Link>
                            : <span>{sesion.nombre}</span>}
                        <button type="button" className="lm-btn-ghost qz-mini" onClick={salir}>{t('nav.salir')}</button>
                    </>
                ) : (
                    pathname !== '/' && <Link to="/">{t('nav.inicio')}</Link>
                )}
            </div>
        </nav>
    );
}
