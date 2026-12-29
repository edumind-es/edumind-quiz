import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../../api';
import { t, mensajeDeError } from '../../i18n';
import { Aviso, Cargando } from '../../components/ui';
import Camino, { Fichas, Resultado } from '../../components/Camino';
import { Area, Autoria, Semaforo } from './RoundPlay';

const LETRA = (i) => String.fromCharCode(65 + i);
const SEGUNDOS_PAUSA = 20;

// Casilla de Pausa (mundo interior): respiración guiada breve. No cambia nada del juego.
function Pausa({ alSeguir }) {
    const [quedan, setQuedan] = useState(SEGUNDOS_PAUSA);
    useEffect(() => {
        const reloj = setInterval(() => setQuedan((s) => Math.max(0, s - 1)), 1000);
        return () => clearInterval(reloj);
    }, []);
    const fase = Math.floor((SEGUNDOS_PAUSA - quedan) / 4) % 2 === 0 ? 'inspirad' : 'espirad';
    return (
        <section className="ea-juego ea-pausa" aria-labelledby="pausa-titulo">
            <p className="lm-kicker">{t('tablero.casilla.pause')}</p>
            <h1 id="pausa-titulo" className="lm-display">{t('tablero.pausaTitulo')}</h1>
            <p className="qz-texto">{t('tablero.pausaTexto')}</p>
            <div className="ea-respira" data-fase={fase} aria-hidden="true"><span /></div>
            <p className="ea-respira__texto" aria-live="polite">{quedan > 0 ? t(`tablero.${fase}`) : t('tablero.pausaFin')}</p>
            <button type="button" className="lm-btn" onClick={alSeguir} autoFocus>{t('tablero.seguir')}</button>
        </section>
    );
}

// Pregunta del tablero (turno, duelo o rebote): opciones, semáforo y, al responder, la corrección.
// `correccion.resolved === false` = duelo respondido por el retador: aún no se enseña la correcta.
function PreguntaTablero({ cabecera, nota, q, elegida, setElegida, seguridad, setSeguridad, correccion, resultado, alResponder, ocupado, error, eleccion, alCerrar }) {
    const corregida = correccion && correccion.resolved !== false;
    const falta = elegida === null ? (seguridad === null ? 'ronda.faltanAmbas' : 'ronda.faltaRespuesta') : (seguridad === null ? 'ronda.faltaSemaforo' : null);
    const luz = correccion?.confidence;
    return (
        <section className="ea-juego" aria-labelledby="tab-preg">
            <div className="ea-cab">
                <div className="ea-cab__izq">
                    <span className="ea-numero">{cabecera}</span>
                    <Area nombre={q.area} id={q.area_id} />
                </div>
            </div>
            {nota && <p className="ea-tablero-nota">{nota}</p>}
            <p className="ea-autor">{q.author ? <Autoria equipo={q.author} /> : t('ronda.preguntaDelDocente')}</p>
            <h1 id="tab-preg" className="ea-enunciado">{q.text}</h1>
            <div className="ea-opciones" role="group" aria-label={t('ronda.opciones')}>
                {q.options.map((opcion, i) => {
                    let clase = 'ea-opcion';
                    let notaOpcion = null;
                    if (corregida) {
                        if (i === correccion.correct_option_index) { clase += ' ea-acierto'; notaOpcion = t('ronda.eraEsta'); }
                        else if (i === elegida) { clase += ' ea-fallo'; notaOpcion = t('ronda.vuestraRespuesta'); }
                        else clase += ' ea-apagada';
                    } else if (correccion && i === elegida) notaOpcion = t('ronda.vuestraRespuesta');
                    return (
                        <button key={i} type="button" className={clase} disabled={Boolean(correccion)}
                            aria-pressed={!correccion && elegida === i} onClick={() => setElegida(i)}>
                            <span className="ea-opcion__letra" aria-hidden="true">{LETRA(i)}</span>
                            <span><span className="qz-solo-lector">{LETRA(i)}. </span>{opcion}{notaOpcion && <span className="ea-opcion__nota">{notaOpcion}</span>}</span>
                        </button>
                    );
                })}
            </div>
            {!correccion && <Semaforo valor={seguridad} alCambiar={setSeguridad} bloqueado={ocupado} />}
            <Aviso>{error}</Aviso>
            <div aria-live="polite">
                {correccion && !corregida && <div className="ea-correccion ea-correccion--espera"><p className="ea-tablero-avance">{resultado}</p></div>}
                {corregida && (
                    <div className="ea-correccion" data-acierto={correccion.correct ? 'true' : 'false'}>
                        <p className="ea-correccion__titulo">
                            {correccion.correct ? t('ronda.correcto') : t('ronda.fallo', { letra: LETRA(correccion.correct_option_index) })}
                        </p>
                        {resultado && <p className="ea-tablero-avance">{resultado}</p>}
                        {luz && (
                            <p className="ea-correccion__brujula">
                                <span className="ea-puntos" data-luz={luz}>{t('brujula.puntos', { n: correccion.compass_points })}</span>
                                <span>{t(`brujula.frase.${luz}.${correccion.correct ? 'acierto' : 'fallo'}`)}</span>
                            </p>
                        )}
                        {correccion.help_token_earned && <p className="ea-tablero-ficha">{t('tablero.fichaGanada')}</p>}
                        {correccion.explanation && <p className="ea-explicacion"><strong>{t('ronda.porque')}</strong>{correccion.explanation}</p>}
                    </div>
                )}
            </div>
            {correccion && eleccion}
            <div className="ea-acciones">
                {!correccion
                    ? (
                        <>
                            <button type="button" className="lm-btn" disabled={falta !== null || ocupado} onClick={alResponder}>{t('ronda.responder')}</button>
                            {falta && <p className="ea-falta">{t(falta)}</p>}
                        </>
                    )
                    : !eleccion && <button type="button" className="lm-btn" autoFocus onClick={alCerrar}>{t('tablero.verTablero')}</button>}
            </div>
        </section>
    );
}

// Casilla de Explica (mundo emocional): el equipo explica una de sus preguntas para la clase
function Explica({ explicacion, ocupado, error, alEnviar }) {
    const [texto, setTexto] = useState('');
    const q = explicacion.question;
    const corto = texto.trim().length < 10;
    return (
        <section className="ea-juego" aria-labelledby="explica-titulo">
            <p className="lm-kicker">{t('tablero.casilla.explain')}</p>
            <h1 id="explica-titulo" className="lm-display">{t('tablero.explicaTitulo')}</h1>
            <p className="qz-texto">{t('tablero.explicaTexto')}</p>
            <div className="ea-explica-pregunta">
                <p className="ea-explica-pregunta__texto">{q.text}</p>
                <ol className="ea-explica-opciones" type="A">
                    {q.options.map((o, i) => (
                        <li key={i} data-correcta={i === q.correct_option_index ? 'true' : undefined}>
                            {o}{i === q.correct_option_index && <strong> · {t('ronda.eraEsta')}</strong>}
                        </li>
                    ))}
                </ol>
            </div>
            <label className="lm-label" htmlFor="explica-texto">{t('tablero.explicaLabel')}</label>
            <textarea id="explica-texto" className="lm-input" rows={4} maxLength={500} value={texto}
                onChange={(e) => setTexto(e.target.value)} aria-describedby="explica-ayuda" />
            <p id="explica-ayuda" className="qz-ayuda">{t('tablero.explicaAyuda', { n: texto.length })}</p>
            <Aviso>{error}</Aviso>
            <div className="ea-acciones">
                <button type="button" className="lm-btn" disabled={ocupado || corto} onClick={() => alEnviar(texto.trim())}>{t('tablero.explicaEnviar')}</button>
                <button type="button" className="lm-btn-ghost" disabled={ocupado} onClick={() => alEnviar(null)}>{t('tablero.explicaNo')}</button>
            </div>
        </section>
    );
}

// Frase del resultado de un duelo desde el punto de vista del equipo
function fraseDuelo(d) {
    if (d.status === 'expired') return t(d.role === 'challenger' ? 'tablero.dueloCaducoRetador' : 'tablero.dueloCaducoRetado', { equipo: d.opponent });
    const clave = d.mine ? (d.theirs ? 'ambos' : 'vosotros') : (d.theirs ? 'ellos' : 'ninguno');
    return t(`tablero.duelo.${clave}`, { equipo: d.opponent });
}

// Tablero de los Cinco Mundos para un equipo: el camino, sus turnos y lo que traen las casillas especiales.
export default function BoardPlay() {
    const [tablero, setTablero] = useState(undefined);  // undefined = cargando; null = no hay tablero
    const [elegida, setElegida] = useState(null);
    const [seguridad, setSeguridad] = useState(null);
    const [correccion, setCorreccion] = useState(null);
    const [jugando, setJugando] = useState(null);       // lo que se respondió: se conserva para enseñar la corrección
    const [pausa, setPausa] = useState(false);
    const [error, setError] = useState('');
    const [ocupado, setOcupado] = useState(false);

    useEffect(() => {
        let vigente = true;
        api.get('/game/board')
            .then((res) => { if (vigente) setTablero(res.data.board); })
            .catch((err) => { if (vigente) { setTablero(null); setError(mensajeDeError(err, 'error.cargar')); } });
        return () => { vigente = false; };
    }, []);

    const me = tablero?.me;
    const turno = me?.turn;

    const hacer = async (accion) => {
        if (ocupado) return;
        setOcupado(true);
        setError('');
        try {
            await accion();
        } catch (err) {
            setError(mensajeDeError(err));
        } finally {
            setOcupado(false);
        }
    };
    const limpiar = () => { setElegida(null); setSeguridad(null); setCorreccion(null); setJugando(null); };

    // Lo que toca responder ahora, por orden: el turno empezado, el duelo y el rebote cogido
    const pendiente = !me ? null
        : turno && !turno.answered ? { tipo: 'turn', id: turno.id, q: turno.question, turno }
            : me.duel ? { tipo: 'duel', id: me.duel.id, q: me.duel.question, duelo: me.duel }
                : me.rebound ? { tipo: 'rebound', id: me.rebound.id, q: me.rebound.question, rebote: me.rebound }
                    : null;
    const activo = jugando ?? pendiente;

    const empezar = () => hacer(async () => {
        const res = await api.post('/game/board/turn');
        limpiar();
        setTablero(res.data.board);
    });

    const cogerRebote = () => hacer(async () => {
        const res = await api.post('/game/board/rebound/take');
        limpiar();
        setTablero(res.data.board);
    });

    const RUTAS = { turn: ['/game/board/turn/answer', 'turn_id'], duel: ['/game/board/duel/answer', 'duel_id'], rebound: ['/game/board/rebound/answer', 'rebound_id'] };
    const responder = () => hacer(async () => {
        const [ruta, campo] = RUTAS[activo.tipo];
        const res = await api.post(ruta, { [campo]: activo.id, selected_index: elegida, confidence: seguridad });
        setJugando(activo);
        setCorreccion(res.data);
        setTablero(res.data.board);
    });

    const ayudar = (teamId) => hacer(async () => {
        const res = await api.post('/game/board/help', { turn_id: turno.id, team_id: teamId });
        setTablero(res.data.board);
    });

    const retar = (teamId) => hacer(async () => {
        const res = await api.post('/game/board/duel', { turn_id: turno.id, team_id: teamId });
        limpiar();   // si se reta, se pasa directamente a la pregunta del duelo
        setTablero(res.data.board);
    });

    const explicar = (texto) => hacer(async () => {
        const res = await api.post('/game/board/explain', { explain_id: me.explain.id, text: texto });
        setTablero(res.data.board);
    });

    const cerrar = () => {
        if (jugando?.tipo === 'turn' && correccion?.landed === 'pause' && correccion.advanced > 0) setPausa(true);
        limpiar();
    };

    // Elección que deja la casilla al caer: Ayuda (regalar una ficha) o Duelo (a quién retar)
    let eleccion = null;
    if (turno?.help_pending) {
        eleccion = (
            <fieldset className="ea-ayuda">
                <legend>{t('tablero.ayudaTitulo')}</legend>
                <p className="qz-texto">{t('tablero.ayudaTexto', { n: me.help_tokens })}</p>
                <div className="ea-acciones">
                    {turno.behind.map((e) => (
                        <button key={e.team_id} type="button" className="lm-btn" disabled={ocupado} onClick={() => ayudar(e.team_id)}>
                            {t('tablero.ayudarA', { equipo: e.team_name, n: e.position })}
                        </button>
                    ))}
                    <button type="button" className="lm-btn-ghost" disabled={ocupado} onClick={() => ayudar(null)}>{t('tablero.noAyudar')}</button>
                </div>
            </fieldset>
        );
    } else if (turno?.duel_pending) {
        eleccion = (
            <fieldset className="ea-ayuda ea-duelo">
                <legend>{t('tablero.dueloTitulo')}</legend>
                <p className="qz-texto">{t('tablero.dueloTexto')}</p>
                <div className="ea-acciones">
                    {turno.rivals.map((e) => (
                        <button key={e.team_id} type="button" className="lm-btn" disabled={ocupado} onClick={() => retar(e.team_id)}>
                            {t('tablero.retarA', { equipo: e.team_name, n: e.position })}
                        </button>
                    ))}
                    <button type="button" className="lm-btn-ghost" disabled={ocupado} onClick={() => retar(null)}>{t('tablero.noRetar')}</button>
                </div>
            </fieldset>
        );
    }

    const marco = (contenido) => <div className="lm-page qz-pagina"><div className="lm-wrap">{contenido}</div></div>;

    if (tablero === undefined) return marco(<Cargando />);
    if (tablero === null) {
        return marco(
            <section className="ea-juego">
                <h1 className="lm-display">{t('tablero.titulo')}</h1>
                <Aviso>{error}</Aviso>
                {!error && <p className="qz-texto">{t('tablero.noHay')}</p>}
                <Link className="lm-btn-ghost" to="/team">{t('ronda.volver')}</Link>
            </section>,
        );
    }
    if (pausa) return marco(<Pausa alSeguir={() => setPausa(false)} />);

    if (activo) {
        let cabecera, nota = null, resultado = null;
        if (activo.tipo === 'turn') {
            cabecera = t('tablero.turnoEn', { n: activo.turno.start_position, total: tablero.length });
            if (activo.turno.start_cell === 'rebound') nota = t('tablero.notaRebote');
            if (correccion) {
                resultado = correccion.advanced > 0 ? t('tablero.avanzais', { casilla: me.position }) : t('tablero.osQuedais', { casilla: me.position });
                if (correccion.landed === 'rebound' && correccion.advanced > 0) resultado += ' ' + t('tablero.caeRebote');
                if (correccion.landed === 'explain' && correccion.advanced > 0 && !me.explain) resultado += ' ' + t('tablero.caeExplicaSinPreguntas');
            }
        } else if (activo.tipo === 'duel') {
            cabecera = t('tablero.dueloContra', { equipo: activo.duelo.opponent });
            nota = t(activo.duelo.role === 'challenger' ? 'tablero.dueloNotaRetador' : 'tablero.dueloNotaRetado', { equipo: activo.duelo.opponent });
            if (correccion) resultado = correccion.resolved ? fraseDuelo(correccion.result) : t('tablero.dueloGuardado', { equipo: activo.duelo.opponent });
        } else {
            cabecera = t('tablero.reboteDe', { equipo: activo.rebote.from });
            nota = t('tablero.reboteNota');
            if (correccion) resultado = correccion.advanced > 0 ? t('tablero.reboteAcierto', { casilla: me.position }) : t('tablero.reboteFallo');
        }
        return marco(
            <PreguntaTablero cabecera={cabecera} nota={nota} q={activo.q} elegida={elegida} setElegida={setElegida}
                seguridad={seguridad} setSeguridad={setSeguridad} correccion={correccion} resultado={resultado}
                alResponder={responder} ocupado={ocupado} error={error}
                eleccion={activo.tipo === 'turn' ? eleccion : null} alCerrar={cerrar} />,
        );
    }

    if (me.explain) return marco(<Explica key={me.explain.id} explicacion={me.explain} ocupado={ocupado} error={error} alEnviar={explicar} />);

    // El tablero
    const avisos = [
        ...me.duels_waiting.map((e) => t('tablero.esperandoDuelo', { equipo: e })),
        ...me.duels_recent.map(fraseDuelo),
        ...me.explains.map((e) => t(`tablero.explicacion.${e.status}`, { pregunta: e.question })),
    ];
    return marco(
        <section className="ea-juego" aria-labelledby="tab-titulo">
            <p className="lm-kicker">{t(tablero.mode === 'race' ? 'tablero.modo.race' : 'tablero.modo.coop')} · {t('tablero.sesionN', { n: tablero.session })}</p>
            <h1 id="tab-titulo" className="lm-display">{t('tablero.titulo')}</h1>
            <Resultado tablero={tablero} />
            <div className="ea-final__cifras">
                <div className="ea-cifra">
                    <p className="ea-cifra__etiqueta">{t('tablero.vuestraCasilla')}</p>
                    <p className="ea-cifra__valor">{me.position} <small>/ {tablero.length}</small></p>
                </div>
                <div className="ea-cifra">
                    <p className="ea-cifra__etiqueta">{t('tablero.turnosSesion')}</p>
                    <p className="ea-cifra__valor">{me.turns_left}</p>
                </div>
                <div className="ea-cifra">
                    <p className="ea-cifra__etiqueta">{t('tablero.fichasAyuda')}</p>
                    <p className="ea-cifra__valor">{me.help_tokens}</p>
                    <p className="ea-cifra__nota">{t('tablero.racha', { n: me.streak })}</p>
                </div>
            </div>
            <Aviso>{error}</Aviso>
            {eleccion}
            <div className="ea-acciones" style={{ margin: '0 0 1.4rem' }}>
                <button type="button" className="lm-btn" disabled={ocupado || me.turns_left <= 0 || tablero.finished || Boolean(eleccion)} onClick={empezar}>{t('tablero.jugarTurno')}</button>
                {me.turns_left <= 0 && !tablero.finished && <p className="ea-falta">{me.position >= tablero.length ? t('tablero.enMetaVosotros') : t('tablero.sinTurnos')}</p>}
                <Link className="lm-btn-ghost" to="/team">{t('ronda.volver')}</Link>
            </div>
            {(me.rebounds_available > 0 || avisos.length > 0) && (
                <div className="ea-tablero-avisos">
                    {me.rebounds_available > 0 && (
                        <div className="ea-bandeja">
                            <p><strong>{t('tablero.bandeja', { n: me.rebounds_available })}</strong> {me.can_take_rebound ? t('tablero.bandejaTexto') : t('tablero.bandejaYa')}</p>
                            {me.can_take_rebound && <button type="button" className="lm-btn-ghost" disabled={ocupado || Boolean(eleccion)} onClick={cogerRebote}>{t('tablero.cogerRebote')}</button>}
                        </div>
                    )}
                    {avisos.length > 0 && (
                        <>
                            <h2 className="qz-h2">{t('tablero.avisos')}</h2>
                            <ul className="ea-avisos">{avisos.map((a, i) => <li key={i}>{a}</li>)}</ul>
                        </>
                    )}
                </div>
            )}
            <Camino tablero={tablero} propio={me.team_id} />
            <h2 className="qz-h2" style={{ marginTop: '1.6rem' }}>{t('tablero.equipos')}</h2>
            <Fichas tablero={tablero} propio={me.team_id} />
            <p className="qz-ayuda" style={{ marginTop: '1rem' }}>{t(tablero.mode === 'race' ? 'tablero.reglasRace' : 'tablero.reglasCoop', { limite: tablero.turn_limit })}</p>
        </section>,
    );
}
