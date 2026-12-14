// Sesiones guardadas en el navegador (localStorage). Hay dos, independientes:
// la del docente y la del equipo. Pueden convivir en el mismo navegador.
// Las claves coinciden con las descritas en PRIVACY.md.

const CLAVES_DOCENTE = ['token', 'role', 'name'];
const CLAVES_EQUIPO = ['team_token', 'team_name', 'team_id', 'proposal_id'];

// localStorage puede fallar (modo privado, almacenamiento bloqueado): nunca debe romper la app
const leer = (clave) => {
    try { return localStorage.getItem(clave); } catch { return null; }
};
const guardar = (clave, valor) => {
    try { localStorage.setItem(clave, String(valor)); } catch { /* sin almacenamiento: la sesión dura lo que la pestaña */ }
};
const borrar = (claves) => {
    try { claves.forEach((c) => localStorage.removeItem(c)); } catch { /* nada que borrar */ }
};

export function leerSesionDocente() {
    const token = leer('token');
    const role = leer('role');
    if (!token || role === 'team') return null;
    return { token, role, name: leer('name') };
}

export function guardarSesionDocente({ token, role, name }) {
    guardar('token', token);
    guardar('role', role);
    guardar('name', name);
}

export const borrarSesionDocente = () => borrar(CLAVES_DOCENTE);

export function leerSesionEquipo() {
    const token = leer('team_token');
    const name = leer('team_name');
    if (!token || !name) return null;
    return { token, name, id: leer('team_id'), proposalId: leer('proposal_id') };
}

export function guardarSesionEquipo({ token, name, id, proposalId }) {
    guardar('team_token', token);
    guardar('team_name', name);
    guardar('team_id', id);
    guardar('proposal_id', proposalId);
}

export const borrarSesionEquipo = () => borrar(CLAVES_EQUIPO);
