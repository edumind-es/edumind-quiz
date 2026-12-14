// Lo que un equipo escribe no se pierde si falla la red o se recarga la página.
// Todo se guarda en este navegador (localStorage) y por equipo:
//  - borrador: la pregunta que se está escribiendo.
//  - bandeja de salida: preguntas terminadas que no se pudieron enviar; se
//    envían solas al volver la conexión.
// Se borra al enviarse y al pulsar «Salir».
import api from './api';

const claveBorrador = (equipoId) => `borrador_${equipoId}`;
const claveBandeja = (equipoId) => `bandeja_${equipoId}`;
const MAX_EN_BANDEJA = 30;

function leer(clave, porDefecto) {
    try {
        const bruto = localStorage.getItem(clave);
        return bruto ? JSON.parse(bruto) : porDefecto;
    } catch { return porDefecto; }
}
function guardar(clave, valor) {
    try { localStorage.setItem(clave, JSON.stringify(valor)); return true; } catch { return false; }
}
function quitar(clave) {
    try { localStorage.removeItem(clave); } catch { /* nada que quitar */ }
}

export const leerBorrador = (equipoId) => leer(claveBorrador(equipoId), null);
export const guardarBorrador = (equipoId, borrador) => guardar(claveBorrador(equipoId), borrador);
export const quitarBorrador = (equipoId) => quitar(claveBorrador(equipoId));

export const leerBandeja = (equipoId) => leer(claveBandeja(equipoId), []);

// Devuelve false si no se pudo guardar (bandeja llena o navegador sin almacenamiento)
export function ponerEnBandeja(equipoId, cuerpo) {
    const bandeja = leerBandeja(equipoId);
    if (bandeja.length >= MAX_EN_BANDEJA) return false;
    return guardar(claveBandeja(equipoId), [...bandeja, { id: `${Date.now()}-${bandeja.length}`, cuerpo }]);
}

export function quitarDeBandeja(equipoId, id) {
    guardar(claveBandeja(equipoId), leerBandeja(equipoId).filter((p) => p.id !== id));
}

// Intenta enviar todo lo pendiente, en orden. Para en cuanto falla la red.
// Las que el servidor rechaza (por ejemplo, el área ya no existe) se quedan
// marcadas con el motivo para que el equipo decida.
let enviando = false;
export async function enviarBandeja(equipoId) {
    if (enviando) return { enviadas: 0, quedan: leerBandeja(equipoId).length };
    enviando = true;
    let enviadas = 0;
    try {
        for (const pendiente of leerBandeja(equipoId)) {
            if (pendiente.rechazo) continue;
            if (!pendiente.cuerpo.explanation) continue;   // guardada antes de que fuera obligatoria: la completa el equipo
            try {
                await api.post('/student/proposals', pendiente.cuerpo);
                quitarDeBandeja(equipoId, pendiente.id);
                enviadas += 1;
            } catch (error) {
                if (!error.response || error.response.status === 401) break;      // sin red o sin sesión: se reintentará
                const detalle = error.response.data?.detail;
                guardar(claveBandeja(equipoId), leerBandeja(equipoId).map((p) => (
                    p.id === pendiente.id ? { ...p, rechazo: typeof detalle === 'string' ? detalle : String(error.response.status) } : p
                )));
            }
        }
    } finally {
        enviando = false;
    }
    return { enviadas, quedan: leerBandeja(equipoId).length };
}

// Devuelve al formulario una pregunta de la bandeja (por ejemplo, para añadirle la explicación).
// No pisa lo que se esté escribiendo: si hay borrador, devuelve false y no cambia nada.
export function pasarABorrador(equipoId, id) {
    if (leerBorrador(equipoId)) return false;
    const pendiente = leerBandeja(equipoId).find((p) => p.id === id);
    if (!pendiente) return false;
    if (!guardarBorrador(equipoId, { ...pendiente.cuerpo, explanation: pendiente.cuerpo.explanation ?? '' })) return false;
    quitarDeBandeja(equipoId, id);
    return true;
}

// Al pulsar «Salir»: no se deja nada del equipo en un ordenador compartido
export function vaciarLoDelEquipo(equipoId) {
    quitar(claveBorrador(equipoId));
    quitar(claveBandeja(equipoId));
}
