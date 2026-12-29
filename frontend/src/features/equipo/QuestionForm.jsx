import React, { useEffect, useRef, useState } from 'react';
import api from '../../api';
import { t, mensajeDeError } from '../../i18n';
import { Aviso } from '../../components/ui';
import { guardarBorrador, leerBorrador, ponerEnBandeja, quitarBorrador } from '../../bandeja';

const LETRA = (i) => String.fromCharCode(65 + i);

// Formulario para escribir una pregunta nueva o corregir una devuelta (`propuesta`).
export default function QuestionForm({ equipoId, areas, numOpciones, propuesta = null, alEnviar, alCancelar, enfocarExplicacion = false }) {
    // Una pregunta nueva recupera lo que se estaba escribiendo (si se recargó la página o se cortó la red)
    const [borrador] = useState(() => (propuesta ? null : leerBorrador(equipoId)));
    const [areaId, setAreaId] = useState(propuesta?.area_id ?? (areas.some((a) => a.id === borrador?.area_id) ? borrador.area_id : (areas.length === 1 ? areas[0].id : '')));
    const [enunciado, setEnunciado] = useState(propuesta?.question_text ?? borrador?.question_text ?? '');
    const [opciones, setOpciones] = useState(() => {
        const base = propuesta?.options ?? borrador?.options ?? [];
        return Array.from({ length: numOpciones }, (_, i) => base[i] ?? '');
    });
    const [correcta, setCorrecta] = useState(propuesta?.correct_option_index ?? (borrador?.correct_option_index < numOpciones ? borrador.correct_option_index : 0));
    const [explicacion, setExplicacion] = useState(propuesta?.explanation ?? borrador?.explanation ?? '');
    const [pista, setPista] = useState(propuesta?.hint ?? borrador?.hint ?? '');   // opcional: comodín «pista»
    const [enviando, setEnviando] = useState(false);
    const [error, setError] = useState('');
    const campoExplicacion = useRef(null);

    // Pregunta recuperada de la bandeja para añadirle la explicación: el cursor va a ese campo
    useEffect(() => {
        if (enfocarExplicacion) campoExplicacion.current?.focus();
    }, [enfocarExplicacion]);

    // Esto es exactamente lo que se envía al servidor
    const cuerpo = {
        area_id: Number(areaId) || null,
        question_text: enunciado.trim(),
        options: opciones.map((o) => o.trim()),
        correct_option_index: correcta,
        explanation: explicacion.trim(),
        hint: pista.trim() || null,
    };

    // Y así queda guardado en la tabla question_proposals (lo enseña el panel de código).
    // options_json imita el json.dumps(…, ensure_ascii=False) de Python: lista en texto con «, »
    const fila = {
        id: propuesta?.id ?? null,
        question_text: cuerpo.question_text,
        options_json: `[${cuerpo.options.map((o) => JSON.stringify(o)).join(', ')}]`,
        correct_option_index: cuerpo.correct_option_index,
        explanation: cuerpo.explanation || null,
        hint: cuerpo.hint,
        status: 'pending',
        teacher_feedback: propuesta?.teacher_feedback ?? null,
        team_id: equipoId,
        area_id: cuerpo.area_id,
    };

    // El borrador se guarda en este navegador mientras se escribe
    const hayTexto = Boolean(cuerpo.question_text || cuerpo.explanation || cuerpo.options.some(Boolean));
    const borradorJson = JSON.stringify({ area_id: cuerpo.area_id, question_text: enunciado, options: opciones, correct_option_index: correcta, explanation: explicacion, hint: pista });
    useEffect(() => {
        if (propuesta) return;
        if (hayTexto) guardarBorrador(equipoId, JSON.parse(borradorJson));
        else quitarBorrador(equipoId);
    }, [equipoId, propuesta, hayTexto, borradorJson]);

    const cambiarOpcion = (i, valor) => setOpciones(opciones.map((o, j) => (j === i ? valor : o)));

    const enviar = async (e) => {
        e.preventDefault();
        setError('');
        if (!cuerpo.area_id) return setError(t('pregunta.faltaArea'));
        if (!cuerpo.explanation) return setError(t('pregunta.faltaExplicacion'));
        if (new Set(cuerpo.options.map((o) => o.toLowerCase())).size !== cuerpo.options.length) return setError(t('pregunta.repetidas'));
        setEnviando(true);
        try {
            if (propuesta) await api.put(`/student/proposals/${propuesta.id}`, cuerpo);
            else await api.post('/student/proposals', cuerpo);
            quitarBorrador(equipoId);
            alEnviar('enviada');
        } catch (err) {
            // Sin conexión: una pregunta nueva se guarda en la bandeja y se enviará sola
            if (!err.response && !propuesta && ponerEnBandeja(equipoId, cuerpo)) {
                quitarBorrador(equipoId);
                alEnviar('guardada');
            } else {
                setError(mensajeDeError(err, 'pregunta.noEnviada'));
            }
        } finally {
            setEnviando(false);
        }
        return undefined;
    };

    return (
        <div className="qz-con-codigo">
            <form className="qz-tarjeta qz-form" style={{ maxWidth: 'none' }} onSubmit={enviar}>
                <h2 className="qz-h2">{propuesta ? t('pregunta.corregir') : t('pregunta.nueva')}</h2>
                {propuesta?.teacher_feedback && <p className="qz-cita qz-cita--docente"><strong>{t('pregunta.comentarioDocente')}</strong>{propuesta.teacher_feedback}</p>}
                <p className="qz-ayuda" style={{ margin: 0 }}>{t('pregunta.sinDatos')}</p>
                {borrador && <p className="qz-ayuda" style={{ margin: 0 }} role="status">{t('pregunta.borradorRecuperado')}</p>}
                <Aviso>{error}</Aviso>

                <div>
                    <label className="lm-label" htmlFor="qf-area">{t('pregunta.area')}</label>
                    <select id="qf-area" className="lm-select" value={areaId} required onChange={(e) => setAreaId(e.target.value)}>
                        <option value="">{t('pregunta.eligeArea')}</option>
                        {areas.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
                    </select>
                </div>

                <div>
                    <label className="lm-label" htmlFor="qf-texto">{t('pregunta.enunciado')}</label>
                    <textarea id="qf-texto" className="lm-textarea" value={enunciado} minLength={3} maxLength={500} required
                        placeholder={t('pregunta.enunciadoEj')} onChange={(e) => setEnunciado(e.target.value)} />
                </div>

                <fieldset style={{ border: 'none', padding: 0, margin: 0, display: 'grid', gap: '.6rem' }}>
                    <legend className="lm-label">{t('pregunta.opciones')}</legend>
                    {opciones.map((opcion, i) => (
                        <div key={i} className="qz-opcion-edit">
                            <input className="lm-input" aria-label={t('pregunta.opcionN', { letra: LETRA(i) })} placeholder={t('pregunta.opcionN', { letra: LETRA(i) })}
                                value={opcion} maxLength={200} required onChange={(e) => cambiarOpcion(i, e.target.value)} />
                            <button type="button" className="lm-btn-ghost qz-marcar" aria-pressed={correcta === i} onClick={() => setCorrecta(i)}>
                                {correcta === i ? t('pregunta.esLaCorrecta') : t('pregunta.marcarCorrecta')}
                            </button>
                        </div>
                    ))}
                </fieldset>

                <div>
                    <label className="lm-label" htmlFor="qf-exp">{t('pregunta.explicacion')}</label>
                    <textarea id="qf-exp" ref={campoExplicacion} className="lm-textarea" value={explicacion} maxLength={1000} required aria-describedby="qf-exp-ayuda"
                        placeholder={t('pregunta.explicacionEj')} onChange={(e) => setExplicacion(e.target.value)} />
                    <p id="qf-exp-ayuda" className="qz-ayuda">{t('pregunta.explicacionAyuda')}</p>
                </div>

                <div>
                    <label className="lm-label" htmlFor="qf-pista">{t('pregunta.pista')}</label>
                    <input id="qf-pista" className="lm-input" value={pista} maxLength={300} aria-describedby="qf-pista-ayuda"
                        placeholder={t('pregunta.pistaEj')} onChange={(e) => setPista(e.target.value)} />
                    <p id="qf-pista-ayuda" className="qz-ayuda">{t('pregunta.pistaAyuda')}</p>
                </div>

                <div className="qz-acciones">
                    <button type="submit" className="lm-btn" disabled={enviando}>{enviando ? t('pregunta.enviando') : t('pregunta.enviar')}</button>
                    {alCancelar && <button type="button" className="lm-btn-ghost" onClick={alCancelar}>{t('comun.cancelar')}</button>}
                </div>
            </form>

            {/* Panel de código: la fila de la base de datos se construye mientras se escribe */}
            <aside className="qz-codigo" aria-labelledby="qf-codigo-titulo">
                <h3 id="qf-codigo-titulo" className="qz-codigo__titulo">{t('pregunta.filaTitulo')}</h3>
                <p className="qz-codigo__tabla">question_proposals</p>
                <pre className="qz-json" aria-label={t('pregunta.filaEtiqueta')}><code>{JSON.stringify(fila, null, 2)}</code></pre>
                <p className="qz-ayuda">{t('pregunta.filaTexto')}</p>
            </aside>
        </div>
    );
}
