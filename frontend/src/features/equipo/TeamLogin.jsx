import React, { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useTeam } from '../../context/TeamContext';
import { t } from '../../i18n';
import { Aviso } from '../../components/ui';

// Entrada de los equipos con su PIN de 6 cifras.
export default function TeamLogin() {
    const [pin, setPin] = useState('');
    const [errorMsg, setErrorMsg] = useState('');
    const { loginTeam } = useTeam();
    const navigate = useNavigate();
    const [parametros] = useSearchParams();
    const sesionCaducada = parametros.get('caducada') === '1';

    const handleSubmit = async (e) => {
        e.preventDefault();
        setErrorMsg('');
        try {
            await loginTeam(pin.trim());
            navigate('/team');
        } catch (err) {
            const estado = err.response?.status;
            // 429: demasiados intentos · 403: partida archivada (el servidor explica el motivo)
            if (estado === 429) setErrorMsg(t('entrada.demasiados'));
            else if (estado === 403) setErrorMsg(err.response?.data?.detail || t('entrada.pinMal'));
            else setErrorMsg(t('entrada.pinMal'));
        }
    };

    return (
        <div className="lm-page lm-alumno qz-pagina">
            <div className="lm-wrap" style={{ maxWidth: '520px' }}>
                <form onSubmit={handleSubmit} style={{ padding: '2.4rem 0' }}>
                    <p className="lm-kicker">{t('entrada.kicker')}</p>
                    <h1 className="lm-display">{t('entrada.titulo')}</h1>
                    <p className="lm-tagline" id="team-pin-ayuda">{t('entrada.ayuda')}</p>
                    <div style={{ margin: '1.6rem 0 1rem' }}>
                        {sesionCaducada && !errorMsg && <Aviso tipo="aviso">{t('entrada.caducada')}</Aviso>}
                        <Aviso>{errorMsg}</Aviso>
                        <label className="lm-label" htmlFor="team-pin">{t('entrada.pin')}</label>
                        <input
                            id="team-pin"
                            className="lm-input qz-pin"
                            style={{ fontSize: '2rem', textAlign: 'center' }}
                            type="text"
                            inputMode="numeric"
                            autoComplete="off"
                            pattern="[0-9]*"
                            maxLength={6}
                            placeholder="000000"
                            value={pin}
                            onChange={(e) => setPin(e.target.value.replace(/\D/g, ''))}
                            aria-describedby="team-pin-ayuda"
                            aria-invalid={errorMsg ? true : undefined}
                            required
                        />
                    </div>
                    <button type="submit" className="lm-btn" style={{ width: '100%' }}>{t('entrada.entrar')}</button>
                </form>
            </div>
        </div>
    );
}
