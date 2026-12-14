import React, { useState } from 'react';
import api from '../../api';
import useCarga from '../../hooks/useCarga';
import { t, mensajeDeError } from '../../i18n';
import { Aviso, BotonConfirmar, Cargando } from '../../components/ui';

const ESTADOS = ['pending', 'returned', 'validated', 'rejected'];
const LETRA = (i) => String.fromCharCode(65 + i);

// Revisión de las preguntas que proponen los equipos: aprobar, devolver con comentario o rechazar.
export default function Revision({ partidaId, recuento, alCambiar }) {
    const [estado, setEstado] = useState('pending');
    const { datos: preguntas, error: errorCarga, cargando, recargar } = useCarga(`/teacher/proposals/${partidaId}/questions?status=${estado}`);
    const [error, setError] = useState('');

    const revisar = async (id, cuerpo) => {
        setError('');
        try {
            await api.put(`/teacher/questions/${id}/review`, cuerpo);
            recargar();
            alCambiar();
        } catch (err) {
            setError(mensajeDeError(err));
        }
    };

    return (
        <>
            <div className="qz-filtros" role="group" aria-label={t('revision.filtro')}>
                {ESTADOS.map((e) => (
                    <button key={e} type="button" aria-pressed={estado === e} onClick={() => setEstado(e)}>
                        {t(`estado.${e}.plural`)} · {recuento[e] ?? 0}
                    </button>
                ))}
            </div>
            <Aviso>{error || errorCarga}</Aviso>
            {cargando && <Cargando />}
            {preguntas && preguntas.length === 0 && <p className="qz-vacio">{t(`revision.vacio.${estado}`)}</p>}
            {preguntas && preguntas.map((p) => <Pregunta key={`${p.id}-${p.status}`} p={p} revisar={revisar} />)}
        </>
    );
}

function Pregunta({ p, revisar }) {
    const [devolviendo, setDevolviendo] = useState(false);
    const [comentario, setComentario] = useState('');

    const devolver = (e) => {
        e.preventDefault();
        revisar(p.id, { status: 'returned', teacher_feedback: comentario });
    };

    return (
        <article className="qz-pregunta" aria-labelledby={`preg-${p.id}`}>
            <div className="qz-pregunta__cab">
                <span className="qz-datos">
                    <span className="qz-dato">{p.team_name}</span>
                    <span className="qz-dato">{p.area_name}</span>
                </span>
                <span className={`qz-marca qz-marca--${p.status}`}>{t(`estado.${p.status}`)}</span>
            </div>
            <h3 id={`preg-${p.id}`}>{p.question_text}</h3>
            <ol className="qz-opciones">
                {p.options.map((opcion, i) => (
                    <li key={i} className={i === p.correct_option_index ? 'qz-correcta' : undefined} data-marca={t('revision.correcta')}>
                        <b>{LETRA(i)}</b><span>{opcion}</span>
                    </li>
                ))}
            </ol>
            {p.explanation
                ? <p className="qz-cita"><strong>{t('revision.explicacion')}</strong>{p.explanation}</p>
                : <p className="qz-cita qz-cita--falta"><strong>{t('revision.sinExplicacion')}</strong>{t('revision.sinExplicacionTexto')}</p>}
            {p.hint && <p className="qz-cita"><strong>{t('revision.pista')}</strong>{p.hint}</p>}
            {p.teacher_feedback && <p className="qz-cita qz-cita--docente"><strong>{t('revision.tuComentario')}</strong>{p.teacher_feedback}</p>}

            {devolviendo ? (
                <form className="qz-form" onSubmit={devolver}>
                    <div>
                        <label className="lm-label" htmlFor={`com-${p.id}`}>{t('revision.comentario')}</label>
                        <textarea id={`com-${p.id}`} className="lm-textarea" value={comentario} maxLength={1000} required autoFocus
                            placeholder={t('revision.comentarioEj')} onChange={(e) => setComentario(e.target.value)} />
                    </div>
                    <div className="qz-acciones">
                        <button type="submit" className="lm-btn">{t('revision.enviarDevolucion')}</button>
                        <button type="button" className="lm-btn-ghost" onClick={() => setDevolviendo(false)}>{t('comun.cancelar')}</button>
                    </div>
                </form>
            ) : (
                <div className="qz-acciones">
                    {p.status !== 'validated' && <button type="button" className="lm-btn" onClick={() => revisar(p.id, { status: 'validated' })}>{t('revision.aprobar')}</button>}
                    {p.status !== 'returned' && <button type="button" className="lm-btn-ghost" onClick={() => setDevolviendo(true)}>{t('revision.devolver')}</button>}
                    {p.status !== 'rejected' && (
                        <BotonConfirmar pregunta={t('revision.rechazarPregunta')} onConfirmar={() => revisar(p.id, { status: 'rejected' })}>
                            {t('revision.rechazar')}
                        </BotonConfirmar>
                    )}
                </div>
            )}
        </article>
    );
}
