import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import useCarga from '../../hooks/useCarga';
import { t } from '../../i18n';
import { Aviso, Cargando } from '../../components/ui';
import QuestionForm from './QuestionForm';
import Valoraciones from '../../components/Valoraciones';
import { enviarBandeja, leerBandeja, pasarABorrador, quitarDeBandeja } from '../../bandeja';

const LETRA = (i) => String.fromCharCode(65 + i);

// Sala del equipo: cómo va la partida, escribir preguntas y ver qué ha dicho el docente.
export default function TeamHome() {
    const panel = useCarga('/student/panel');
    const propuestas = useCarga('/student/proposals');
    const valoraciones = useCarga('/student/ratings');   // qué opinan los demás equipos de las preguntas aprobadas
    const [corrigiendo, setCorrigiendo] = useState(null);   // propuesta devuelta que se está corrigiendo
    const [enviada, setEnviada] = useState('');             // '' | 'enviada' | 'guardada'
    const [enviadas, setEnviadas] = useState(0);             // vacía el formulario justo al enviar, no al recargar la lista

    const equipoId = panel.datos?.team.id;
    const [bandeja, setBandeja] = useState([]);
    const [recuperadas, setRecuperadas] = useState(0);       // vuelve a montar el formulario con la pregunta recuperada
    const [avisoBandeja, setAvisoBandeja] = useState('');
    const [enviadasAlRecuperar, setEnviadasAlRecuperar] = useState(-1);   // solo se enfoca hasta el siguiente envío
    const recargarPanel = panel.recargar;
    const recargarPropuestas = propuestas.recargar;

    // Envía lo que quedó pendiente por falta de conexión y refresca las listas
    const vaciarBandeja = useCallback(async () => {
        if (!equipoId) return;
        const { enviadas: cuantas } = await enviarBandeja(equipoId);
        // Solo se actualiza si ha cambiado algo: una lista nueva idéntica provocaría un pintado inútil
        setBandeja((actual) => {
            const nueva = leerBandeja(equipoId);
            return JSON.stringify(nueva) === JSON.stringify(actual) ? actual : nueva;
        });
        if (cuantas > 0) { recargarPanel(); recargarPropuestas(); }
    }, [equipoId, recargarPanel, recargarPropuestas]);

    // Al entrar y cada vez que vuelve la conexión
    useEffect(() => {
        if (!equipoId) return undefined;
        const reloj = setTimeout(vaciarBandeja, 0);
        window.addEventListener('online', vaciarBandeja);
        return () => { clearTimeout(reloj); window.removeEventListener('online', vaciarBandeja); };
    }, [equipoId, vaciarBandeja]);

    const trasEnviar = (resultado) => {
        setCorrigiendo(null);
        setEnviada(resultado);
        setEnviadas((n) => n + 1);
        setBandeja(leerBandeja(equipoId));
        panel.recargar();
        propuestas.recargar();
        window.scrollTo({ top: 0 });
    };

    // Una pregunta de la bandeja sin explicación vuelve al formulario para completarla
    const completar = (id) => {
        if (!pasarABorrador(equipoId, id)) { setAvisoBandeja(t('bandeja.terminadAntes')); return; }
        setAvisoBandeja('');
        setBandeja(leerBandeja(equipoId));
        setRecuperadas((n) => n + 1);
        setEnviadasAlRecuperar(enviadas);
    };

    if (panel.cargando) return <div className="lm-page lm-alumno qz-pagina"><div className="lm-wrap"><Cargando /></div></div>;
    if (!panel.datos) return <div className="lm-page lm-alumno qz-pagina"><div className="lm-wrap" style={{ paddingTop: '2rem' }}><Aviso>{panel.error}</Aviso></div></div>;

    const { team, game, areas } = panel.datos;
    const lista = propuestas.datos ?? [];

    return (
        <div className="lm-page lm-alumno qz-pagina">
            <div className="lm-wrap">
                <header className="qz-cabecera">
                    <p className="lm-kicker">{game.name}</p>
                    <h1 className="lm-display">{t('equipo.hola', { nombre: team.name })}</h1>
                </header>

                <Aviso>{panel.error || propuestas.error}</Aviso>
                {enviada && <Aviso tipo="aviso">{t(enviada === 'guardada' ? 'equipo.guardadaSinConexion' : 'equipo.enviada')}</Aviso>}

                {bandeja.length > 0 && (
                    <section className="qz-tarjeta" aria-labelledby="eq-bandeja" style={{ marginBottom: '1.4rem' }}>
                        <h2 id="eq-bandeja" className="qz-h2">{t('bandeja.titulo', { n: bandeja.length })}</h2>
                        <p className="qz-texto">{t('bandeja.texto')}</p>
                        <Aviso tipo="aviso">{avisoBandeja}</Aviso>
                        <ul className="qz-filas">
                            {bandeja.map((p) => (
                                <li key={p.id} className="qz-fila">
                                    <span>
                                        <span style={{ fontWeight: 600 }}>{p.cuerpo.question_text}</span>
                                        {p.rechazo && <span className="qz-ayuda" style={{ display: 'block' }}>{t('bandeja.rechazada')} {p.rechazo}</span>}
                                        {!p.rechazo && !p.cuerpo.explanation && <span className="qz-ayuda" style={{ display: 'block' }}>{t('bandeja.faltaExplicacion')}</span>}
                                    </span>
                                    {!p.cuerpo.explanation && <button type="button" className="lm-btn-ghost" onClick={() => completar(p.id)}>{t('bandeja.completar')}</button>}
                                    <button type="button" className="lm-btn-ghost qz-peligro" onClick={() => { quitarDeBandeja(equipoId, p.id); setBandeja(leerBandeja(equipoId)); }}>{t('bandeja.descartar')}</button>
                                </li>
                            ))}
                        </ul>
                        <div className="qz-acciones" style={{ marginTop: '1rem' }}>
                            <button type="button" className="lm-btn" onClick={vaciarBandeja}>{t('bandeja.enviarAhora')}</button>
                        </div>
                    </section>
                )}

                <section aria-labelledby="eq-avance" className="qz-tarjeta">
                    <h2 id="eq-avance" className="qz-h2">{t('equipo.avanceTitulo')}</h2>
                    <p className="qz-texto">{t('equipo.avanceTexto', { n: game.min_questions })}</p>
                    {areas.length === 0 ? <p className="qz-vacio">{t('equipo.sinAreas')}</p> : (
                        <ul className="qz-filas">
                            {areas.map((a) => (
                                <li key={a.id} className="qz-fila">
                                    <span className="qz-fila__titulo">{a.name}</span>
                                    <span className="qz-avance" role="img" aria-label={t('equipo.avanceArea', { n: a.approved, total: a.required })}>
                                        <i style={{ width: `${Math.min(100, (a.approved / a.required) * 100)}%` }} />
                                    </span>
                                    <span className="qz-datos">
                                        <span className="qz-dato">{t('equipo.avanceArea', { n: Math.min(a.approved, a.required), total: a.required })}</span>
                                        <span className="qz-dato">{t('equipo.vuestras', { n: a.own_approved })}</span>
                                    </span>
                                </li>
                            ))}
                        </ul>
                    )}
                    <div className="qz-acciones" style={{ marginTop: '1.2rem' }}>
                        {game.ready
                            ? <Link className="lm-btn" to="/team/game">{t('equipo.jugar')}</Link>
                            : <span className="qz-dato">{t('equipo.aunNo')}</span>}
                        {game.has_board && <Link className="lm-btn" to="/team/board">{t('tablero.ir')}</Link>}
                        <Link className="lm-btn-ghost" to="/team/scoreboard">{t('equipo.verMarcador')}</Link>
                    </div>
                </section>

                <section className="qz-seccion" aria-label={t('pregunta.nueva')}>
                    {areas.length > 0 && (
                        <QuestionForm
                            key={corrigiendo ? `c-${corrigiendo.id}` : `n-${enviadas}-${recuperadas}`}
                            equipoId={team.id}
                            areas={areas}
                            numOpciones={game.num_options}
                            propuesta={corrigiendo}
                            alEnviar={trasEnviar}
                            alCancelar={corrigiendo ? () => setCorrigiendo(null) : null}
                            enfocarExplicacion={!corrigiendo && recuperadas > 0 && enviadasAlRecuperar === enviadas}
                        />
                    )}
                </section>

                {valoraciones.datos?.length > 0 && (
                    <section className="qz-seccion" aria-labelledby="eq-valoraciones">
                        <h2 id="eq-valoraciones" className="qz-h2">{t('valorar.tituloEquipo')}</h2>
                        <p className="qz-texto">{t('valorar.textoEquipo')}</p>
                        <Valoraciones filas={valoraciones.datos} />
                    </section>
                )}

                <section className="qz-seccion" aria-labelledby="eq-propuestas">
                    <h2 id="eq-propuestas" className="qz-h2">{t('equipo.vuestrasPreguntas')}</h2>
                    {propuestas.cargando && <Cargando />}
                    {propuestas.datos && lista.length === 0 && <p className="qz-vacio">{t('equipo.ninguna')}</p>}
                    {lista.map((p) => (
                        <article key={p.id} className="qz-pregunta">
                            <div className="qz-pregunta__cab">
                                <span className="qz-dato">{p.area_name}</span>
                                <span className={`qz-marca qz-marca--${p.status}`}>{t(`estado.${p.status}`)}</span>
                            </div>
                            <h3>{p.question_text}</h3>
                            <ol className="qz-opciones">
                                {p.options.map((opcion, i) => (
                                    <li key={i} className={i === p.correct_option_index ? 'qz-correcta' : undefined} data-marca={t('revision.correcta')}>
                                        <b>{LETRA(i)}</b><span>{opcion}</span>
                                    </li>
                                ))}
                            </ol>
                            {p.hint && <p className="qz-ayuda"><strong>{t('revision.pista')}</strong> {p.hint}</p>}
                            {p.teacher_feedback && p.status !== 'validated' && (
                                <p className="qz-cita qz-cita--docente"><strong>{t('pregunta.comentarioDocente')}</strong>{p.teacher_feedback}</p>
                            )}
                            {(p.status === 'returned' || p.status === 'pending') && (
                                <button type="button" className="lm-btn-ghost" onClick={() => { setEnviada(''); setCorrigiendo(p); window.scrollTo({ top: 0 }); }}>
                                    {p.status === 'returned' ? t('equipo.corregir') : t('equipo.cambiar')}
                                </button>
                            )}
                        </article>
                    ))}
                </section>
            </div>
        </div>
    );
}
