// Lo que un equipo escribe no se pierde si falla la red o se recarga la página.
// Todo se guarda en este navegador (localStorage) y por equipo:
//  - borrador: la pregunta que se está escribiendo.
//  - bandeja de salida: preguntas terminadas que no se pudieron enviar; se
//    envían solas al volver la conexión.
// Se borra al enviarse y al pulsar «Salir».
//
// El número de equipo no basta para saber de quién es lo guardado: al borrar un
// equipo, la base de datos reutiliza su número. Por eso se guarda al lado una marca
// del equipo real y, al entrar con el PIN, lo que no sea de ese equipo se borra.
import api from './api';

const claveBorrador = (equipoId) => `borrador_${equipoId}`;
const claveBandeja = (equipoId) => `bandeja_${equipoId}`;
const claveMarca = (equipoId) => `marca_${equipoId}`;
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

// Marca del equipo real: la huella del PIN que el servidor firma dentro de la sesión
// (cambia con cada equipo aunque repita número, nombre y partida). No es el PIN ni
// permite deducirlo sin la clave del servidor. Si la sesión no la trae (servidor
// que aún no liga la sesión al PIN), se usa el nombre y la partida.
function marcaDe({ token, name, proposalId }) {
    try {
        const datos = JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')));
        if (typeof datos.pin === 'string' && datos.pin) return `pin:${datos.pin}`;
    } catch { /* sesión sin el formato esperado: vale la marca de reserva */ }
    return `nombre:${proposalId}:${name}`;
}

// Al entrar con el PIN: si lo guardado con este número es de otro equipo (o no se
// sabe de quién), se borra. El mismo equipo que vuelve a entrar lo conserva todo.
export function alEntrarEquipo(sesion) {
    const marca = marcaDe(sesion);
    if (leer(claveMarca(sesion.id), null) !== marca) {
        quitar(claveBorrador(sesion.id));
        quitar(claveBandeja(sesion.id));
    }
    guardar(claveMarca(sesion.id), marca);
}

// Al abrir la app con una sesión ya guardada (por ejemplo, una anterior a esta marca):
// lo que haya se queda a nombre de esa sesión, para que su equipo no lo pierda.
export function adoptarLoGuardado(sesion) {
    if (sesion && leer(claveMarca(sesion.id), null) === null) guardar(claveMarca(sesion.id), marcaDe(sesion));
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
    quitar(claveMarca(equipoId));
}
