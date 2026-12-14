// Textos de la interfaz. Cada pantalla pide sus textos con t('clave'), nunca los
// escribe a mano: así añadir un idioma es añadir un fichero como es.js.
import es from './es';
import gl from './gl';
import en from './en';
import ca from './ca';
import eu from './eu';

const DICCIONARIOS = { es, gl, en, ca, eu };

// Los idiomas que ofrece el selector. `revision`: traducción pendiente de que la
// revise una persona que hable el idioma (se avisa en el propio selector).
export const IDIOMAS = [
    { codigo: 'es', nombre: 'Castellano' },
    { codigo: 'gl', nombre: 'Galego' },
    { codigo: 'en', nombre: 'English' },
    { codigo: 'ca', nombre: 'Català', revision: true },
    { codigo: 'eu', nombre: 'Euskara', revision: true },
];

const CLAVE_GUARDADA = 'idioma';

// Idioma inicial: el que la persona eligió en este navegador; si no, el del
// navegador si está entre los disponibles; si no, castellano.
function idiomaInicial() {
    try {
        const guardado = localStorage.getItem(CLAVE_GUARDADA);
        if (guardado && DICCIONARIOS[guardado]) return guardado;
    } catch { /* sin almacenamiento: se usa el del navegador */ }
    const delNavegador = (navigator.language || 'es').slice(0, 2).toLowerCase();
    return DICCIONARIOS[delNavegador] ? delNavegador : 'es';
}

export const idioma = idiomaInicial();
document.documentElement.lang = idioma;

// Cambia el idioma y recarga: todas las pantallas se pintan de nuevo en el idioma elegido
export function cambiarIdioma(codigo) {
    if (!DICCIONARIOS[codigo] || codigo === idioma) return;
    try { localStorage.setItem(CLAVE_GUARDADA, codigo); } catch { /* se aplicará solo en esta carga */ }
    window.location.reload();
}

// t('equipos.cuantos', { n: 3 }) → sustituye {n} en el texto.
// Si falta una clave en un idioma, se muestra en castellano.
export function t(clave, valores) {
    return tEn(idioma, clave, valores);
}

// Igual que t(), pero en un idioma concreto: por ejemplo, las hojas de los equipos
// se imprimen en el idioma que elige el docente, aunque use la app en otro.
export function tEn(codigo, clave, valores) {
    let texto = (DICCIONARIOS[codigo] ?? DICCIONARIOS[idioma])[clave] ?? es[clave] ?? clave;
    if (valores) {
        for (const [nombre, valor] of Object.entries(valores)) {
            texto = texto.replaceAll(`{${nombre}}`, String(valor));
        }
    }
    return texto;
}

const ESTADOS_CON_TEXTO = [401, 403, 404, 409, 422, 429];

// Mensaje legible de un error de la API. El servidor explica el motivo en
// castellano (`detail`); en los demás idiomas se muestra un mensaje general
// traducido según el tipo de error.
export function mensajeDeError(error, clavePorDefecto = 'error.generico') {
    if (!error?.response) return t('error.sinConexion');
    const detalle = error.response.data?.detail;
    if (idioma === 'es' && typeof detalle === 'string' && detalle) return detalle;
    const estado = error.response.status;
    if (idioma !== 'es' && ESTADOS_CON_TEXTO.includes(estado)) return t(`error.${estado}`);
    return t(clavePorDefecto);
}
