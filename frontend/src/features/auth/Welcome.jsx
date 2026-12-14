import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import useInstancia from '../../hooks/useInstancia';
import { t } from '../../i18n';
import { useAuth } from '../../context/AuthContext';
import { useTeam } from '../../context/TeamContext';

// Portada en Sistema Lámina EDUmind (nivel 2).
// Canon: edumind.es/design/lamina.html
const ENTRADAS = [
    { num: '01', clave: 'docente', ruta: '/teacher/login', rutaConSesion: '/teacher/dashboard', color: 'var(--lm-mental-text)' },
    { num: '02', clave: 'equipos', ruta: '/team/login', rutaConSesion: '/team', color: 'var(--lm-social-text)' },
    { num: '03', clave: 'express', ruta: '/express', rutaConSesion: '/express', color: 'var(--lm-emocional-text)' },
];

export default function Welcome() {
    const navigate = useNavigate();
    const { user } = useAuth();
    const { team } = useTeam();
    const instancia = useInstancia();
    // Con la sesión ya abierta se va directamente a su pantalla
    const sesion = { docente: user, equipos: team };
    const destino = (entrada) => (sesion[entrada.clave] ? entrada.rutaConSesion : entrada.ruta);

    return (
        <div className="lm-page qz-pagina">
            <div className="lm-wrap">
                <div className="lm-plate-meta">
                    <span className="lm-fig">EDUmind · Quiz</span>
                    <span>{t('portada.fig')}</span>
                </div>

                <header className="qz-portada">
                    <div>
                        <p className="lm-kicker">{t('portada.kicker')}</p>
                        <h1 className="lm-display">Quiz<br />EDUmind</h1>
                        <p className="lm-tagline">{t('portada.entrada')}</p>
                    </div>
                    <img src="/logo.png" alt="" style={{ width: '110px', height: '110px', objectFit: 'contain' }} />
                </header>

                {instancia?.needs_setup && (
                    <div className="lm-auto qz-aviso qz-aviso--aviso" role="status" style={{ margin: '1.4rem 0 0', maxWidth: '760px' }}>
                        <span className="lm-flag">{t('comun.aviso')}</span>
                        {t('instalar.pendiente')} <Link to="/setup">{t('instalar.enlace')}</Link>
                    </div>
                )}

                <nav aria-labelledby="portada-entradas" style={{ padding: '1.2rem 0 2rem', maxWidth: '760px' }}>
                    <h2 id="portada-entradas" className="lm-sub">{t('portada.elige')}</h2>
                    <ul className="qz-entradas">
                        {ENTRADAS.map((entrada) => (
                            <li key={entrada.clave}>
                                <button type="button" className="qz-entrada" onClick={() => navigate(destino(entrada))}>
                                    <span className="lm-num" style={{ color: entrada.color }} aria-hidden="true">{entrada.num}</span>
                                    <span>
                                        <span className="qz-entrada__titulo">{t(`portada.${entrada.clave}`)}</span>
                                        <span className="qz-entrada__texto">{t(`portada.${entrada.clave}Texto`)}</span>
                                    </span>
                                    <span aria-hidden="true" className="qz-dato">→</span>
                                </button>
                            </li>
                        ))}
                    </ul>
                </nav>
            </div>
        </div>
    );
}
