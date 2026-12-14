import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../../api';
import useInstancia from '../../hooks/useInstancia';
import { t, mensajeDeError } from '../../i18n';
import { Aviso, Cargando } from '../../components/ui';

// Primera instalación: crea la primera cuenta de docente con el código que el
// servidor escribió en su registro al arrancar.
export default function Setup() {
    const instancia = useInstancia();
    const [f, setF] = useState({ code: '', username: '', password: '', repetida: '' });
    const [error, setError] = useState('');
    const [enviando, setEnviando] = useState(false);
    const cambiar = (campo) => (e) => setF({ ...f, [campo]: e.target.value });

    const enviar = async (e) => {
        e.preventDefault();
        setError('');
        if (f.password !== f.repetida) return setError(t('cuenta.noCoinciden'));
        setEnviando(true);
        try {
            await api.post('/auth/setup', { code: f.code, username: f.username, password: f.password });
            // Recarga completa: la app vuelve a preguntar al servidor y ya no ofrece la instalación
            window.location.assign('/teacher/login?instalada=1');
        } catch (err) {
            setError(mensajeDeError(err));
            setEnviando(false);
        }
        return undefined;
    };

    return (
        <div className="lm-page qz-pagina">
            <div className="lm-wrap">
                <div className="lm-plate-meta">
                    <span className="lm-fig">EDUmind · Quiz</span>
                    <span>{t('instalar.fig')}</span>
                </div>
                <header className="qz-cabecera">
                    <p className="lm-kicker">{t('instalar.kicker')}</p>
                    <h1 className="lm-display">{t('instalar.titulo')}</h1>
                </header>

                {!instancia && <Cargando />}
                {instancia && !instancia.needs_setup && (
                    <>
                        <Aviso tipo="aviso">{t('instalar.yaHecha')}</Aviso>
                        <Link className="lm-btn" to="/teacher/login">{t('instalar.irAEntrar')}</Link>
                    </>
                )}
                {instancia?.needs_setup && (
                    <form className="qz-form" onSubmit={enviar} style={{ maxWidth: '460px' }}>
                        <p className="qz-texto" style={{ margin: 0 }}>{t('instalar.entrada')}</p>
                        <Aviso>{error}</Aviso>
                        <div>
                            <label className="lm-label" htmlFor="in-codigo">{t('instalar.codigo')}</label>
                            <input id="in-codigo" className="lm-input qz-pin" style={{ textTransform: 'uppercase' }} autoComplete="off" spellCheck={false}
                                placeholder="XXXX-XXXX" maxLength={20} required aria-describedby="in-codigo-ayuda" value={f.code} onChange={cambiar('code')} />
                            <p className="qz-ayuda" id="in-codigo-ayuda">{t('instalar.codigoAyuda')}</p>
                        </div>
                        <div>
                            <label className="lm-label" htmlFor="in-usuario">{t('instalar.usuario')}</label>
                            <input id="in-usuario" className="lm-input" autoComplete="username" minLength={3} maxLength={50} pattern="[\w.\-]+" required
                                aria-describedby="in-usuario-ayuda" value={f.username} onChange={cambiar('username')} />
                            <p className="qz-ayuda" id="in-usuario-ayuda">{t('instalar.usuarioAyuda')}</p>
                        </div>
                        <div>
                            <label className="lm-label" htmlFor="in-clave">{t('instalar.clave')}</label>
                            <input id="in-clave" className="lm-input" type="password" autoComplete="new-password" minLength={8} required
                                aria-describedby="in-clave-ayuda" value={f.password} onChange={cambiar('password')} />
                            <p className="qz-ayuda" id="in-clave-ayuda">{t('instalar.claveAyuda')}</p>
                        </div>
                        <div>
                            <label className="lm-label" htmlFor="in-repetida">{t('instalar.claveRepetida')}</label>
                            <input id="in-repetida" className="lm-input" type="password" autoComplete="new-password" minLength={8} required value={f.repetida} onChange={cambiar('repetida')} />
                        </div>
                        <div><button type="submit" className="lm-btn" disabled={enviando}>{t('instalar.crear')}</button></div>
                    </form>
                )}
            </div>
        </div>
    );
}
