import { idioma } from './i18n';

// Fecha larga en el idioma elegido a partir de «2027-08-31» → «31 de agosto de 2027»
export function fechaLarga(iso) {
    if (!iso) return '';
    const [anio, mes, dia] = iso.split('-').map(Number);
    return new Intl.DateTimeFormat(idioma, { day: 'numeric', month: 'long', year: 'numeric' }).format(new Date(anio, mes - 1, dia));
}

// Día del año «08-31» → «31 de agosto»
export function diaDelAnio(mmdd) {
    if (!mmdd) return '';
    const [mes, dia] = mmdd.split('-').map(Number);
    return new Intl.DateTimeFormat(idioma, { day: 'numeric', month: 'long' }).format(new Date(2001, mes - 1, dia));
}
