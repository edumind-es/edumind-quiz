import React, { useEffect, useState } from 'react';
import { t } from '../i18n';

// Franja que avisa cuando el navegador se queda sin conexión
export default function AvisoConexion() {
    const [conectado, setConectado] = useState(() => navigator.onLine);
    useEffect(() => {
        const si = () => setConectado(true);
        const no = () => setConectado(false);
        window.addEventListener('online', si);
        window.addEventListener('offline', no);
        return () => { window.removeEventListener('online', si); window.removeEventListener('offline', no); };
    }, []);
    return (
        <div role="status" aria-live="polite">
            {!conectado && <p className="qz-sin-conexion">{t('conexion.sin')}</p>}
        </div>
    );
}
