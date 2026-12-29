import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../../api';
import { t, mensajeDeError } from '../../i18n';
import { Aviso, Cargando } from '../../components/ui';

const LETRA = (i) => String.fromCharCode(65 + i);

// Semáforo de la Brújula (docs/DISENO_JUEGO.md, sección 3). El orden es el de un semáforo.
const LUCES = ['high', 'medium', 'low'];

// «Pregunta de Las Águilas», con el nombre del equipo destacado (el orden depende del idioma)
export function Autoria({ equipo }) {
    const [antes, despues = ''] = t('ronda.preguntaDe', { equipo: '\u0000' }).split('\u0000');
    return <>{antes}<b>{equipo}</b>{despues}</>;
}

// Color de un área: uno de los cinco mundos según su número (áreas seguidas, colores distintos)
export function Area({ nombre, id }) {
    if (!nombre) return null;
    return <span className="ea-area" data-mundo={(id ?? 0) % 5}>{nombre}</span>;
}

// Una casilla por pregunta: respondidas (acierto o fallo), la actual y las que faltan
function Avance({ ronda, actual }) {
    const casillas = Array.from({ length: ronda.total }, (_, i) => {
        const r = ronda.results?.[i];
        if (r) return r.correct ? 'acierto' : 'fallo';
        return i === actual ? 'actual' : 'pendiente';
    });
    return (
        <ol className="ea-avance" aria-label={t('ronda.avance', { n: ronda.answered, total: ronda.total })}>
            {casillas.map((estado, i) => (
                <li key={i} data-estado={estado}>
                    <span aria-hidden="true">{estado === 'acierto' ? '✓' : estado === 'fallo' ? '×' : ''}</span>
                    <span className="qz-solo-lector">{t(`ronda.casilla.${estado}`, { n: i + 1 })}</span>
                </li>
            ))}
        </ol>
    );
}

export function Semaforo({ valor, alCambiar, bloqueado }) {
    return (
        <fieldset className="ea-semaforo">
            <legend>{t('brujula.pregunta')}</legend>
            <p className="ea-semaforo__ayuda">{t('brujula.ayuda')}</p>
            <div className="ea-semaforo__luces">
                {LUCES.map((luz) => (
                    <button key={luz} type="button" className="ea-luz" data-luz={luz} aria-pressed={valor === luz}
                        disabled={bloqueado} onClick={() => alCambiar(luz)}>
                        <span className="ea-luz__punto" aria-hidden="true" />
                        {t(`brujula.${luz}`)}
                    </button>
                ))}
            </div>
        </fieldset>
    );
}

// Valoración opcional de la pregunta (docs/DISENO_JUEGO.md, 4.9). Le llega al equipo autor y al docente.
const VALORACIONES = ['clear', 'confusing', 'easy'];

function Valorar({ valor, alValorar, ocupado, aviso }) {
    return (
        <fieldset className="ea-valorar">
            <legend>{t('valorar.pregunta')}</legend>
            <div className="ea-valorar__botones">
                {VALORACIONES.map((v) => (
                    <button key={v} type="button" className="ea-valor" aria-pressed={valor === v}
                        aria-busy={ocupado} onClick={() => alValorar(v)}>
                        {t(`valorar.${v}`)}
                    </button>
                ))}
            </div>
            <p className="ea-valorar__nota" aria-live="polite">{aviso || t(valor ? 'valorar.gracias' : 'valorar.opcional')}</p>
        </fieldset>
    );
}

// Comodines de la ronda (docs/DISENO_JUEGO.md, 4.10): un 50/50 y una pista del autor.
// Si no se pueden usar en esta pregunta, se ven desactivados y se dice por qué.
function Comodines({ ronda, pregunta, alUsar, ocupado }) {
    const libres = ronda.wildcards ?? { fifty: false, hint: false };
    const motivo = {
        fifty: !libres.fifty ? 'comodin.usado' : pregunta.options.length < 3 ? 'comodin.fiftyNoCabe' : null,
        hint: !libres.hint ? 'comodin.usado' : !pregunta.has_hint ? 'comodin.sinPista' : null,
    };
    // Ya usado en esta misma pregunta: no hace falta explicar nada
    if (pregunta.removed?.length) motivo.fifty = 'comodin.usadoAqui';
    if (pregunta.hint) motivo.hint = 'comodin.usadoAqui';
    return (
        <div className="ea-comodines" role="group" aria-label={t('comodin.titulo')}>
            {['fifty', 'hint'].map((tipo) => (
                <span key={tipo} className="ea-comodin">
                    <button type="button" className="ea-comodin__boton" disabled={Boolean(motivo[tipo]) || ocupado}
                        aria-describedby={motivo[tipo] ? `comodin-${tipo}` : undefined} onClick={() => alUsar(tipo)}>
                        {t(`comodin.${tipo}`)}
                    </button>
                    {motivo[tipo] && <span id={`comodin-${tipo}`} className="ea-comodin__nota">{t(motivo[tipo])}</span>}
                </span>
            ))}
        </div>
    );
}

// Cuenta atrás de la pregunta (tiempo opcional que elige el docente). El servidor dice
// cuánto queda, así que recargar no reinicia el reloj. Al llegar a 0 avisa una sola vez.
function Reloj({ total, restante, parado, alAcabar }) {
    const [queda, setQueda] = useState(restante);
    const alAcabarRef = useRef(alAcabar);
    useEffect(() => { alAcabarRef.current = alAcabar; });
    useEffect(() => {
        if (parado) return undefined;
        const fin = Date.now() + restante * 1000;
        let avisado = false;
        const tic = () => {
            const s = Math.max(0, (fin - Date.now()) / 1000);
            setQueda(s);
            if (s <= 0 && !avisado) { avisado = true; alAcabarRef.current(); }
        };
        tic();
        const reloj = setInterval(tic, 250);
        return () => clearInterval(reloj);
    }, [restante, parado]);
    const segundos = Math.ceil(queda);
    const poco = segundos <= 10;
    return (
        <div className="ea-reloj" data-poco={poco ? 'true' : 'false'}>
            <span className="ea-reloj__cifra" role="timer" aria-label={t('reloj.quedan', { n: segundos })}>
                {Math.floor(segundos / 60)}:{String(segundos % 60).padStart(2, '0')}
            </span>
            <span className="ea-reloj__barra" aria-hidden="true"><i style={{ width: `${Math.min(100, (queda / total) * 100)}%` }} /></span>
            {/* Solo dos avisos para lectores de pantalla: a los 10 segundos y al acabar */}
            <span className="qz-solo-lector" aria-live="assertive">{segundos === 10 ? t('reloj.diez') : segundos === 0 ? t('reloj.fin') : ''}</span>
        </div>
    );
}

// Pantalla final: resultado, Brújula, resumen por colores y repaso de la ronda
function Final({ ronda, error, otraRonda }) {
    const [todas, setTodas] = useState(false);
    const [mejor, setMejor] = useState(null);
    useEffect(() => {
        let vigente = true;
        api.get('/game/scoreboard')
            .then((res) => {
                if (!vigente) return;
                const fila = res.data.teams.find((e) => e.team_id === res.data.own_team_id);
                if (fila?.rounds > 1) setMejor(fila);
            })
            .catch(() => { /* sin marcador: la pantalla final se ve igual, sin comparación */ });
        return () => { vigente = false; };
    }, []);

    const repaso = ronda.review ?? [];
    const porLuz = LUCES.map((luz) => {
        const de = repaso.filter((p) => p.confidence === luz);
        return { luz, total: de.length, aciertos: de.filter((p) => p.correct).length };
    }).filter((x) => x.total > 0);
    const falladas = repaso.filter((p) => !p.correct);
    const visibles = todas ? repaso : falladas;
    const pleno = ronda.score === ronda.total;

    return (
        <section className="ea-juego" aria-labelledby="fin-titulo">
            <p className="lm-kicker">{t('ronda.terminada')}</p>
            <h1 id="fin-titulo" className="lm-display">
                {pleno && <span aria-hidden="true">🎉 </span>}{t('ronda.resultado')}
            </h1>

            <div className="ea-final__cifras">
                <div className="ea-cifra">
                    <p className="ea-cifra__etiqueta">{t('ronda.aciertosTitulo')}</p>
                    <p className="ea-cifra__valor" aria-label={t('ronda.aciertosDe', { n: ronda.score, total: ronda.total })}>
                        {ronda.score} <small>/ {ronda.total}</small>
                    </p>
                    <p className="ea-cifra__nota">{t(pleno ? 'ronda.pleno' : 'ronda.animo')}</p>
                </div>
                <div className="ea-cifra ea-cifra--brujula">
                    <p className="ea-cifra__etiqueta">{t('brujula.nombre')}</p>
                    <p className="ea-cifra__valor" aria-label={t('brujula.deMaximo', { n: ronda.compass, max: ronda.compass_max })}>
                        {ronda.compass} <small>/ {ronda.compass_max}</small>
                    </p>
                    <p className="ea-cifra__nota">{t('brujula.queEs')}</p>
                </div>
            </div>

            {porLuz.length > 0 && (
                <>
                    <h2 className="qz-h2">{t('brujula.resumenTitulo')}</h2>
                    <ul className="ea-resumen">
                        {porLuz.map(({ luz, total, aciertos }) => (
                            <li key={luz}>
                                <span className="ea-luz__punto ea-punto" data-luz={luz} aria-hidden="true" />
                                {t('brujula.resumen', { luz: t(`brujula.${luz}`), n: aciertos, total })}
                            </li>
                        ))}
                    </ul>
                </>
            )}

            {mejor?.best && (
                <p className="qz-texto">{t('ronda.mejorHastaAhora', { n: mejor.best.score, total: mejor.best.total, brujula: mejor.compass.best })}</p>
            )}

            <Aviso>{error}</Aviso>
            <div className="ea-acciones" style={{ margin: '1.2rem 0 2rem' }}>
                <button type="button" className="lm-btn" onClick={otraRonda}>{t('ronda.otra')}</button>
                <Link className="lm-btn-ghost" to="/team/scoreboard">{t('equipo.verMarcador')}</Link>
                <Link className="lm-btn-ghost" to="/team">{t('ronda.volver')}</Link>
            </div>

            {repaso.length > 0 && (
                <>
                    <h2 className="qz-h2">{t(todas ? 'ronda.repasoTodas' : 'ronda.repasoFalladas')}</h2>
                    {visibles.length === 0 && <p className="qz-texto">{t('ronda.sinFalladas')}</p>}
                    <ol className="ea-repaso">
                        {visibles.map((p) => (
                            <li key={p.number} data-acierto={p.correct ? 'true' : 'false'}>
                                <Area nombre={p.area} id={p.area_id} />
                                <h3>{p.text}</h3>
                                {p.timed_out && <p>{t('reloj.sinResponder')}</p>}
                                {p.selected_index !== p.correct_option_index && p.selected_index !== null && (
                                    <p>{t('ronda.vosotrosDijisteis', { letra: LETRA(p.selected_index), texto: p.options[p.selected_index] })}</p>
                                )}
                                <p><strong>{t('ronda.laCorrecta', { letra: LETRA(p.correct_option_index), texto: p.options[p.correct_option_index] })}</strong></p>
                                {p.explanation && <p className="ea-explicacion"><strong>{t('ronda.porque')}</strong>{p.explanation}</p>}
                                {p.author && <p className="qz-ayuda">{t('ronda.preguntaDe', { equipo: p.author })}</p>}
                            </li>
                        ))}
                    </ol>
                    <p style={{ marginTop: '1rem' }}>
                        <button type="button" className="lm-btn-ghost" onClick={() => setTodas(!todas)}>
                            {t(todas ? 'ronda.verSoloFalladas' : 'ronda.verTodas')}
                        </button>
                    </p>
                </>
            )}
        </section>
    );
}

// Una ronda de la partida: preguntas de una en una, corregidas en el servidor.
export default function RoundPlay() {
    const [ronda, setRonda] = useState(null);          // estado que devuelve el servidor
    const [pregunta, setPregunta] = useState(null);    // la que está en pantalla (se conserva al ver la corrección)
    const [elegida, setElegida] = useState(null);
    const [seguridad, setSeguridad] = useState(null);   // semáforo de la Brújula
    const [correccion, setCorreccion] = useState(null); // { correct, correct_option_index, explanation, compass_points }
    const [error, setError] = useState('');
    const [enviando, setEnviando] = useState(false);
    const [valoracion, setValoracion] = useState(null);
    const [valorando, setValorando] = useState(false);
    const [avisoValorar, setAvisoValorar] = useState('');
    const [usandoComodin, setUsandoComodin] = useState(false);

    // Al entrar: retoma la ronda a medias o empieza una nueva
    useEffect(() => {
        let vigente = true;
        api.post('/game/round')
            .then((res) => {
                if (!vigente) return;
                setRonda(res.data.round);
                setPregunta(res.data.round.question);
            })
            .catch((err) => vigente && setError(mensajeDeError(err, 'ronda.noEmpieza')));
        return () => { vigente = false; };
    }, []);

    const limpiar = () => { setElegida(null); setSeguridad(null); setCorreccion(null); setValoracion(null); setAvisoValorar(''); };

    const valorar = async (valor) => {
        if (valorando) return;
        setValorando(true);
        setAvisoValorar('');
        try {
            await api.post(`/game/rounds/${ronda.round_id}/rating`, { position: pregunta.position, rating: valor });
            setValoracion(valor);
        } catch {
            // No bloquea el juego: se puede seguir sin valorar
            setAvisoValorar(t('valorar.noGuardada'));
        } finally {
            setValorando(false);
        }
    };

    const usarComodin = async (tipo) => {
        if (usandoComodin) return;
        setUsandoComodin(true);
        setError('');
        try {
            const res = await api.post('/game/round/wildcard', { position: pregunta.position, kind: tipo });
            setRonda(res.data.round);
            setPregunta(res.data.round.question);
            // Si la opción elegida era una de las descartadas, se quita la elección
            if (res.data.round.question.removed.includes(elegida)) setElegida(null);
        } catch (err) {
            setError(mensajeDeError(err, 'comodin.noUsado'));
        } finally {
            setUsandoComodin(false);
        }
    };

    // alAcabarse: se envía lo que haya marcado; si falta la opción o el semáforo, va sin responder
    const responder = async (alAcabarse = false) => {
        if (enviando || correccion) return;
        const completa = elegida !== null && seguridad !== null;
        if (!completa && !alAcabarse) return;
        setEnviando(true);
        setError('');
        try {
            const res = await api.post('/game/round/answer', completa
                ? { position: pregunta.position, selected_index: elegida, confidence: seguridad }
                : { position: pregunta.position, selected_index: null, confidence: null });
            setCorreccion(res.data);
            setRonda(res.data.round);
        } catch (err) {
            if (err.response?.status === 409) {
                // La respuesta anterior sí llegó (se cortó la red a la vuelta): se sigue desde donde dice el servidor
                try {
                    const actual = (await api.get('/game/round')).data.round;
                    if (actual) { setRonda(actual); setPregunta(actual.question); limpiar(); setError(t('ronda.yaRespondida')); }
                    else { setRonda((r) => ({ ...r, finished: true, question: null })); setPregunta(null); }
                } catch (otro) {
                    setError(mensajeDeError(otro, 'ronda.noComprobada'));
                }
            } else {
                setError(mensajeDeError(err, 'ronda.noComprobada'));
            }
        } finally {
            setEnviando(false);
        }
    };

    // La siguiente se pide al servidor: así empieza a contar su tiempo justo ahora
    const siguiente = async () => {
        if (ronda.finished) { setPregunta(null); limpiar(); return; }
        try {
            const actual = (await api.get('/game/round')).data.round;
            if (actual) { setRonda(actual); setPregunta(actual.question); }
            else setPregunta(ronda.question);
        } catch {
            setPregunta(ronda.question);
        }
        limpiar();
    };

    const otraRonda = async () => {
        setError('');
        try {
            const res = await api.post('/game/round');
            setRonda(res.data.round);
            setPregunta(res.data.round.question);
            limpiar();
        } catch (err) {
            setError(mensajeDeError(err, 'ronda.noEmpieza'));
        }
    };

    const marco = (contenido) => (
        <div className="lm-page qz-pagina"><div className="lm-wrap">{contenido}</div></div>
    );

    if (!ronda) {
        return marco(error
            ? <div className="ea-juego"><Aviso>{error}</Aviso><Link className="lm-btn-ghost" to="/team">{t('ronda.volver')}</Link></div>
            : <Cargando />);
    }

    // Ronda terminada y corrección de la última pregunta ya vista
    if (ronda.finished && !correccion) return marco(<Final ronda={ronda} error={error} otraRonda={otraRonda} />);

    const numero = pregunta.number;
    const falta = elegida === null ? (seguridad === null ? 'ronda.faltanAmbas' : 'ronda.faltaRespuesta') : (seguridad === null ? 'ronda.faltaSemaforo' : null);
    const luz = correccion?.confidence;
    // Lo que de verdad se envió: nada si se acabó el tiempo sin terminar de elegir
    const enviada = correccion?.timed_out ? null : elegida;

    return marco(
        <section className="ea-juego" aria-labelledby="preg-actual">
            <div className="ea-cab">
                <div className="ea-cab__izq">
                    <span className="ea-numero">{t('ronda.preguntaN', { n: numero, total: ronda.total })}</span>
                    <Area nombre={pregunta.area} id={pregunta.area_id} />
                </div>
                <div className="ea-marcadores" aria-live="polite">
                    <span className="ea-chip">{t('ronda.aciertosTitulo')} <b>{ronda.score}</b></span>
                    <span className="ea-chip">{t('brujula.nombre')} <b>{ronda.compass ?? 0}</b></span>
                </div>
            </div>
            <Avance ronda={ronda} actual={numero - 1} />

            {(ronda.seconds > 0 || !correccion) && (
                <div className="ea-ayudas">
                    {ronda.seconds > 0 && pregunta.time_left != null && (
                        <Reloj key={pregunta.position} total={ronda.seconds} restante={pregunta.time_left}
                            parado={Boolean(correccion)} alAcabar={() => responder(true)} />
                    )}
                    {!correccion && <Comodines ronda={ronda} pregunta={pregunta} alUsar={usarComodin} ocupado={usandoComodin || enviando} />}
                </div>
            )}

            <p className="ea-autor">
                {pregunta.author ? <Autoria equipo={pregunta.author} /> : t('ronda.preguntaDelDocente')}
            </p>
            <h1 id="preg-actual" className="ea-enunciado">{pregunta.text}</h1>
            {pregunta.hint && (
                <p className="ea-pista" role="note"><strong>{t('comodin.pistaDe')}</strong>{pregunta.hint}</p>
            )}

            <div className="ea-opciones" role="group" aria-label={t('ronda.opciones')}>
                {pregunta.options.map((opcion, i) => {
                    let clase = 'ea-opcion';
                    let nota = null;
                    const descartada = pregunta.removed?.includes(i);
                    if (correccion) {
                        if (i === correccion.correct_option_index) { clase += ' ea-acierto'; nota = t('ronda.eraEsta'); }
                        else if (i === enviada) { clase += ' ea-fallo'; nota = t('ronda.vuestraRespuesta'); }
                        else clase += ' ea-apagada';
                    } else if (descartada) {
                        clase += ' ea-apagada ea-descartada';
                        nota = t('comodin.descartada');
                    }
                    return (
                        <button key={i} type="button" className={clase} disabled={Boolean(correccion) || descartada}
                            aria-pressed={!correccion && elegida === i} onClick={() => setElegida(i)}>
                            <span className="ea-opcion__letra" aria-hidden="true">{LETRA(i)}</span>
                            <span><span className="qz-solo-lector">{LETRA(i)}. </span>{opcion}{nota && <span className="ea-opcion__nota">{nota}</span>}</span>
                        </button>
                    );
                })}
            </div>

            {!correccion && <Semaforo valor={seguridad} alCambiar={setSeguridad} bloqueado={enviando} />}

            <Aviso>{error}</Aviso>
            <div aria-live="polite">
                {correccion && (
                    <div className="ea-correccion" data-acierto={correccion.correct ? 'true' : 'false'}>
                        <p className="ea-correccion__titulo">
                            {correccion.correct ? t('ronda.correcto')
                                : correccion.timed_out ? t('reloj.finCorreccion', { letra: LETRA(correccion.correct_option_index) })
                                    : t('ronda.fallo', { letra: LETRA(correccion.correct_option_index) })}
                        </p>
                        {luz && (
                            <p className="ea-correccion__brujula">
                                <span className="ea-puntos" data-luz={luz}>{t('brujula.puntos', { n: correccion.compass_points })}</span>
                                <span>{t(`brujula.frase.${luz}.${correccion.correct ? 'acierto' : 'fallo'}`)}</span>
                            </p>
                        )}
                        {correccion.explanation && <p className="ea-explicacion"><strong>{t('ronda.porque')}</strong>{correccion.explanation}</p>}
                    </div>
                )}
            </div>
            {correccion && !pregunta.own && (
                <Valorar valor={valoracion} alValorar={valorar} ocupado={valorando} aviso={avisoValorar} />
            )}
            <div className="ea-acciones">
                {!correccion ? (
                    <>
                        <button type="button" className="lm-btn" disabled={falta !== null || enviando} onClick={() => responder()}>{t('ronda.responder')}</button>
                        {falta && <p className="ea-falta">{t(falta)}</p>}
                    </>
                ) : (
                    <button type="button" className="lm-btn" autoFocus onClick={siguiente}>{ronda.finished ? t('ronda.verResultado') : t('ronda.siguiente')}</button>
                )}
            </div>
        </section>
    );
}
