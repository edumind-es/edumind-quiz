import axios from 'axios';
import { leerSesionDocente, leerSesionEquipo, borrarSesionDocente, borrarSesionEquipo } from './sesion';

const api = axios.create({
    baseURL: '/api',
});

// Cada ruta usa la sesión que le corresponde: las del docente empiezan por
// /teacher; las del equipo, por /student o /game. Así las dos sesiones pueden
// convivir en el mismo navegador sin pisarse.
const esRutaDeDocente = (url = '') => url.startsWith('/teacher');
const esRutaDeEquipo = (url = '') => url.startsWith('/student') || url.startsWith('/game');

api.interceptors.request.use((config) => {
    let token = null;
    if (esRutaDeDocente(config.url)) token = leerSesionDocente()?.token;
    else if (esRutaDeEquipo(config.url)) token = leerSesionEquipo()?.token;
    if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
});

// Sesión caducada o no válida (401): se cierra esa sesión y se vuelve a su
// pantalla de entrada con un aviso, en vez de dejar la pantalla vacía.
let redirigiendo = false;   // varias peticiones pueden fallar a la vez: se redirige una sola vez

api.interceptors.response.use(
    (response) => response,
    (error) => {
        const url = error.config?.url || '';
        if (error.response?.status === 401 && !redirigiendo) {
            redirigiendo = esRutaDeDocente(url) || esRutaDeEquipo(url);
            if (esRutaDeDocente(url)) {
                borrarSesionDocente();
                window.location.assign('/teacher/login?caducada=1');
            } else if (esRutaDeEquipo(url)) {
                borrarSesionEquipo();
                window.location.assign('/team/login?caducada=1');
            }
        }
        return Promise.reject(error);
    }
);

export default api;
