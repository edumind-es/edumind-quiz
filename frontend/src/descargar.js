import api from './api';

// Descarga un fichero de la API (con la sesión del docente) y lo guarda con el
// nombre que propone el servidor.
export default async function descargar(url, nombrePorDefecto = 'exportacion') {
    const res = await api.get(url, { responseType: 'blob' });
    const cabecera = res.headers['content-disposition'] || '';
    const conTildes = cabecera.match(/filename\*=UTF-8''([^;]+)/i);
    const simple = cabecera.match(/filename="([^"]+)"/i);
    const nombre = conTildes ? decodeURIComponent(conTildes[1]) : (simple ? simple[1] : nombrePorDefecto);

    const enlace = document.createElement('a');
    enlace.href = URL.createObjectURL(res.data);
    enlace.download = nombre;
    document.body.appendChild(enlace);
    enlace.click();
    enlace.remove();
    setTimeout(() => URL.revokeObjectURL(enlace.href), 1000);
    return nombre;
}
