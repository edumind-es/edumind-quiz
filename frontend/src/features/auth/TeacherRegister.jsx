import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useNavigate, Link } from 'react-router-dom';
import useInstancia from '../../hooks/useInstancia';
import { t, mensajeDeError } from '../../i18n';
import { Aviso } from '../../components/ui';

export default function TeacherRegister() {
    const [conCorreo, setConCorreo] = useState(false);   // false = solo usuario y contraseña
    const [username, setUsername] = useState('');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [errorMsg, setErrorMsg] = useState('');
    const { registerTeacher } = useAuth();
    const navigate = useNavigate();
    // El servidor decide si admite altas (ALLOW_TEACHER_REGISTRATION); por defecto está cerrado
    const instancia = useInstancia();
    const abierto = instancia?.registration_open === true;

    const handleSubmit = async (e) => {
        e.preventDefault();
        setErrorMsg('');
        try {
            await registerTeacher(username, password, conCorreo ? email : null);
            navigate('/teacher/dashboard');
        } catch (error) {
            setErrorMsg(mensajeDeError(error, 'registro.noCompletado'));
        }
    };

    return (
        <div className="lm-page qz-pagina">
            <div className="lm-wrap">
                <div className="lm-plate-meta">
                    <span className="lm-fig">EDUmind · Quiz</span>
                    <span>{t('registro.fig')}</span>
                </div>
                <div style={{ maxWidth: '480px', padding: '2.2rem 0 3rem' }}>
                    <p className="lm-kicker">{t('acceso.kicker')}</p>
                    <h1 className="lm-display" style={{ fontSize: 'clamp(2rem,5vw,3rem)' }}>{t('registro.titulo')}</h1>
                    <p className="lm-tagline" style={{ marginBottom: '1.2rem' }}>{t('registro.entrada')}</p>

                    {instancia && !abierto && (
                        <Aviso tipo="aviso">
                            {t('registro.cerrado')}
                            {instancia.contact && <> <a href={`mailto:${instancia.contact}`}>{instancia.contact}</a></>}
                        </Aviso>
                    )}

                    <fieldset className="qz-grupo">
                        <legend className="lm-sub">{t('registro.privacidad')}</legend>
                        <div className="qz-filtros" style={{ width: '100%' }}>
                            <button type="button" style={{ flex: 1 }} aria-pressed={!conCorreo} onClick={() => setConCorreo(false)}>{t('registro.maxima')}</button>
                            <button type="button" style={{ flex: 1 }} aria-pressed={conCorreo} onClick={() => setConCorreo(true)}>{t('registro.conCorreo')}</button>
                        </div>
                        <p className="qz-ayuda" aria-live="polite">{t(conCorreo ? 'registro.conCorreoTexto' : 'registro.maximaTexto')}</p>
                    </fieldset>

                    <form onSubmit={handleSubmit} className="qz-form" style={{ marginTop: '1.4rem' }}>
                        <Aviso>{errorMsg}</Aviso>
                        <div>
                            <label className="lm-label" htmlFor="tr-user">{t('instalar.usuario')}</label>
                            <input id="tr-user" type="text" className="lm-input" autoComplete="username" minLength={3} maxLength={50} pattern="[\w.\-]+"
                                aria-describedby="tr-user-ayuda" value={username} onChange={(e) => setUsername(e.target.value)} required />
                            <p className="qz-ayuda" id="tr-user-ayuda">{t('instalar.usuarioAyuda')}</p>
                        </div>
                        {conCorreo && (
                            <div>
                                <label className="lm-label" htmlFor="tr-email">{t('registro.correo')}</label>
                                <input id="tr-email" type="email" className="lm-input" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
                            </div>
                        )}
                        <div>
                            <label className="lm-label" htmlFor="tr-pass">{t('instalar.clave')}</label>
                            <input id="tr-pass" type="password" className="lm-input" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)}
                                minLength={8} aria-describedby="tr-pass-ayuda" required />
                            <p id="tr-pass-ayuda" className="qz-ayuda">{t('cuenta.claveAyuda')}</p>
                        </div>
                        <button type="submit" className="lm-btn" style={{ width: '100%' }} disabled={!abierto}>{t('registro.crear')}</button>
                        <p className="qz-ayuda">{t('registro.yaTienes')} <Link to="/teacher/login">{t('registro.entra')}</Link></p>
                    </form>
                </div>
            </div>
        </div>
    );
}
