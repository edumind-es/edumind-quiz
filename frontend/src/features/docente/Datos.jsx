import React, { useRef, useState } from 'react';
import api from '../../api';
import descargar from '../../descargar';
import useCarga from '../../hooks/useCarga';
import { fechaLarga } from '../../fechas';
import { t, mensajeDeError } from '../../i18n';
import { Aviso, BotonConfirmar } from '../../components/ui';

const MAX_BYTES_FICHERO = 2 * 1024 * 1024;

// Los datos de una partida: cuándo caduca, exportarlos e importar un banco de preguntas.
export default function Datos({ partida, alCambiar }) {
    const banco = useCarga(`/teacher/proposals/${partida.id}/bank`);
    const [error, setError] = useState('');
    const [aviso, setAviso] = useState('');
    const fichero = useRef(null);

    const exportar = async (url) => {
        setError(''); setAviso('');
        try {
            const nombre = await descargar(url);
            setAviso(t('datos.descargado', { nombre }));
        } catch (err) {
            setError(mensajeDeError(err, 'datos.noDescargado'));
        }
    };

    const importar = async (e) => {
        const elegido = e.target.files?.[0];
        e.target.value = '';                 // permite volver a elegir el mismo fichero
        if (!elegido) return;
        setError(''); setAviso('');
        if (elegido.size > MAX_BYTES_FICHERO) return setError(t('datos.demasiadoGrande'));
        let contenido;
        try {
            contenido = JSON.parse(await elegido.text());
        } catch {
            return setError(t('datos.noEsJson'));
        }
        try {
            const res = await api.post(`/teacher/proposals/${partida.id}/import`, contenido);
            const r = res.data;
            const saltadas = r.skipped_options + r.skipped_duplicates + r.skipped_not_approved;
            setAviso(t('datos.importadas', { n: r.imported }) + (saltadas ? ' ' + t('datos.saltadas', { opciones: r.skipped_options, repetidas: r.skipped_duplicates, sinAprobar: r.skipped_not_approved }) : ''));
            banco.recargar();
            alCambiar();
        } catch (err) {
            setError(mensajeDeError(err, 'datos.noImportado'));
        }
        return undefined;
    };

    const borrarImportada = async (id) => {
        setError(''); setAviso('');
        try {
            await api.delete(`/teacher/bank/${id}`);
            banco.recargar();
            alCambiar();
        } catch (err) {
            setError(mensajeDeError(err));
        }
    };

    const importadas = banco.datos?.imported ?? [];

    return (
        <>
            <p className="qz-texto">
                {partida.archived ? t('datos.noCaducaArchivada')
                    : partida.purge_on ? t('datos.caduca', { fecha: fechaLarga(partida.purge_on) })
                        : t('datos.noCaduca')}
            </p>
            <Aviso>{error || banco.error}</Aviso>
            <Aviso tipo="aviso">{aviso}</Aviso>

            <h3 className="lm-sub">{t('datos.exportarTitulo')}</h3>
            <ul className="qz-filas">
                <li className="qz-fila">
                    <span><span className="qz-fila__titulo">{t('datos.completa')}</span><span className="qz-ayuda" style={{ display: 'block' }}>{t('datos.completaTexto')}</span></span>
                    <button type="button" className="lm-btn-ghost" onClick={() => exportar(`/teacher/proposals/${partida.id}/export?kind=full`)}>{t('datos.descargarJson')}</button>
                </li>
                <li className="qz-fila">
                    <span><span className="qz-fila__titulo">{t('datos.banco')}</span><span className="qz-ayuda" style={{ display: 'block' }}>{t('datos.bancoTexto')}</span></span>
                    <span className="qz-acciones">
                        <button type="button" className="lm-btn-ghost" onClick={() => exportar(`/teacher/proposals/${partida.id}/export?kind=bank`)}>{t('datos.descargarJson')}</button>
                        <button type="button" className="lm-btn-ghost" onClick={() => exportar(`/teacher/proposals/${partida.id}/export.csv`)}>{t('datos.descargarCsv')}</button>
                    </span>
                </li>
            </ul>

            <h3 className="lm-sub">{t('datos.importarTitulo')}</h3>
            <p className="qz-texto">{t('datos.importarTexto', { n: partida.num_options })}</p>
            <input ref={fichero} id="datos-fichero" type="file" accept="application/json,.json" className="qz-solo-lector" onChange={importar} />
            <label htmlFor="datos-fichero" className="lm-btn-ghost" style={{ cursor: 'pointer' }}>{t('datos.elegirFichero')}</label>

            {importadas.length > 0 && (
                <>
                    <h3 className="lm-sub">{t('datos.importadasTitulo', { n: importadas.length })}</h3>
                    <ul className="qz-filas">
                        {importadas.map((q) => (
                            <li key={q.id} className="qz-fila">
                                <span><span style={{ fontWeight: 600 }}>{q.text}</span><span className="qz-dato" style={{ display: 'block' }}>{q.area} · {t('datos.correctaEs', { texto: q.options[q.correct_option_index] })}</span></span>
                                <BotonConfirmar className="lm-btn-ghost qz-mini qz-peligro" pregunta={t('datos.borrarImportadaPregunta')} onConfirmar={() => borrarImportada(q.id)}>{t('comun.borrar')}</BotonConfirmar>
                            </li>
                        ))}
                    </ul>
                </>
            )}
        </>
    );
}
