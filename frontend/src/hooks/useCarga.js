import { useCallback, useEffect, useState } from 'react';
import api from '../api';
import { mensajeDeError } from '../i18n';

// Pide datos a la API y los vuelve a pedir al llamar a recargar().
// `url` nulo = no pedir todavía. `cadaMs` = repetir sola cada tantos milisegundos.
export default function useCarga(url, { cadaMs = 0 } = {}) {
    const [datos, setDatos] = useState(null);
    const [error, setError] = useState('');
    const [vuelta, setVuelta] = useState(0);

    useEffect(() => {
        if (!url) return undefined;
        let vigente = true;
        api.get(url)
            .then((res) => {
                if (!vigente) return;
                setDatos(res.data);
                setError('');
            })
            .catch((err) => vigente && setError(mensajeDeError(err, 'error.cargar')));
        return () => { vigente = false; };
    }, [url, vuelta]);

    useEffect(() => {
        if (!cadaMs) return undefined;
        const reloj = setInterval(() => setVuelta((n) => n + 1), cadaMs);
        return () => clearInterval(reloj);
    }, [cadaMs]);

    // Siempre la misma función: quien la use en un efecto no lo vuelve a disparar en cada pintado
    const recargar = useCallback(() => setVuelta((n) => n + 1), []);
    return { datos, error, cargando: datos === null && !error, recargar };
}
