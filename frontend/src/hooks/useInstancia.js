import { useEffect, useState } from 'react';
import api from '../api';

// Datos públicos de esta instalación (quién responde de los datos, día de purga…).
// Se piden una sola vez y se comparten entre todas las pantallas.
let peticion = null;

export default function useInstancia() {
    const [instancia, setInstancia] = useState(null);
    useEffect(() => {
        let vigente = true;
        peticion = peticion || api.get('/instance').then((res) => res.data).catch(() => { peticion = null; return null; });
        peticion.then((datos) => vigente && setInstancia(datos));
        return () => { vigente = false; };
    }, []);
    return instancia;
}
