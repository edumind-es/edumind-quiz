import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { t } from '../../i18n';
import { Aviso } from '../../components/ui';

export default function TeacherLogin() {
    const [usernameOrEmail, setUsernameOrEmail] = useState('');
    const [password, setPassword] = useState('');
    const [errorMsg, setErrorMsg] = useState('');
    const { loginTeacher } = useAuth();
    const navigate = useNavigate();
    const [parametros] = useSearchParams();
    const sesionCaducada = parametros.get('caducada') === '1';
    const recienInstalada = parametros.get('instalada') === '1';

    const handleSubmit = async (e) => {
        e.preventDefault();
        setErrorMsg('');
        try {
            await loginTeacher(usernameOrEmail, password);
            navigate('/teacher/dashboard');
        } catch (err) {
            // 429: el servidor bloquea un rato tras muchos intentos fallidos
            setErrorMsg(t(err.response?.status === 429 ? 'acceso.demasiados' : (err.response ? 'acceso.incorrecto' : 'error.sinConexion')));
        }
    };

    return (
        <div className="lm-page qz-pagina">
            <div className="lm-wrap">
                <div className="lm-plate-meta">
                    <span className="lm-fig">EDUmind · Quiz</span>
                    <span>{t('acceso.fig')}</span>
                </div>
                <form onSubmit={handleSubmit} className="qz-form" style={{ maxWidth: '420px', padding: '2.2rem 0 3rem' }}>
                    <div>
                        <p className="lm-kicker">{t('acceso.kicker')}</p>
                        <h1 className="lm-display" style={{ fontSize: 'clamp(2rem,5vw,3rem)' }}>{t('acceso.titulo')}</h1>
                    </div>
                    {recienInstalada && !errorMsg && <Aviso tipo="aviso">{t('acceso.recienInstalada')}</Aviso>}
                    {sesionCaducada && !errorMsg && <Aviso tipo="aviso">{t('acceso.caducada')}</Aviso>}
                    <Aviso>{errorMsg}</Aviso>
                    <div>
                        <label className="lm-label" htmlFor="tl-user">{t('acceso.usuario')}</label>
                        <input id="tl-user" type="text" className="lm-input" autoComplete="username" value={usernameOrEmail} onChange={(e) => setUsernameOrEmail(e.target.value)} required />
                    </div>
                    <div>
                        <label className="lm-label" htmlFor="tl-pass">{t('acceso.clave')}</label>
                        <input id="tl-pass" type="password" className="lm-input" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
                    </div>
                    <button type="submit" className="lm-btn" style={{ width: '100%' }}>{t('acceso.entrar')}</button>
                    <p className="qz-ayuda">{t('acceso.sinCuenta')} <Link to="/teacher/register">{t('acceso.registrate')}</Link></p>
                </form>
            </div>
        </div>
    );
}
