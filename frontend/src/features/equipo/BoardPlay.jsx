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

// Tablero de los Cinco Mundos para un equipo: el camino, sus turnos y la pregunta del turno.
export default function BoardPlay() {
    const [tablero, setTablero] = useState(undefined);  // undefined = cargando; null = no hay tablero
    const [elegida, setElegida] = useState(null);
    const [seguridad, setSeguridad] = useState(null);
    const [correccion, setCorreccion] = useState(null);
    const [pregunta, setPregunta] = useState(null);     // el turno empezado: se conserva para enseñar la corrección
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

    const empezar = () => hacer(async () => {
        const res = await api.post('/game/board/turn');
        setTablero(res.data.board);
        setPregunta(res.data.board.me.turn ?? null);
        setElegida(null); setSeguridad(null); setCorreccion(null);
    });

    const responder = () => hacer(async () => {
        const res = await api.post('/game/board/turn/answer', { turn_id: turno.id, selected_index: elegida, confidence: seguridad });
        setCorreccion(res.data);
        setTablero(res.data.board);
    });

    const ayudar = (teamId) => hacer(async () => {
        const res = await api.post('/game/board/help', { turn_id: turno.id, team_id: teamId });
        setTablero(res.data.board);
    });

    const cerrarTurno = () => {
        if (correccion?.landed === 'pause' && correccion.advanced > 0) setPausa(true);
        setCorreccion(null); setPregunta(null); setElegida(null); setSeguridad(null);
    };

    // Casilla de Ayuda con ficha: regalarla a un equipo que va por detrás (los dos avanzan 1)
    const ayuda = turno?.help_pending ? (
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
    ) : null;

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

    // Pregunta del turno (o su corrección)
    const enPregunta = (turno && !turno.answered) || correccion;
    if (enPregunta) {
        // Se guarda el turno al empezar: tras responder, la casilla de salida y la pregunta siguen a la vista
        const actual = pregunta ?? turno;
        const q = actual.question;
        const falta = elegida === null ? (seguridad === null ? 'ronda.faltanAmbas' : 'ronda.faltaRespuesta') : (seguridad === null ? 'ronda.faltaSemaforo' : null);
        const luz = correccion?.confidence;
        return marco(
            <section className="ea-juego" aria-labelledby="tab-preg">
                <div className="ea-cab">
                    <div className="ea-cab__izq">
                        <span className="ea-numero">{t('tablero.turnoEn', { n: actual.start_position, total: tablero.length })}</span>
                        <Area nombre={q.area} id={q.area_id} />
                    </div>
                </div>
                <p className="ea-autor">{q.author ? <Autoria equipo={q.author} /> : t('ronda.preguntaDelDocente')}</p>
                <h1 id="tab-preg" className="ea-enunciado">{q.text}</h1>
                <div className="ea-opciones" role="group" aria-label={t('ronda.opciones')}>
                    {q.options.map((opcion, i) => {
                        let clase = 'ea-opcion';
                        let nota = null;
                        if (correccion) {
                            if (i === correccion.correct_option_index) { clase += ' ea-acierto'; nota = t('ronda.eraEsta'); }
                            else if (i === elegida) { clase += ' ea-fallo'; nota = t('ronda.vuestraRespuesta'); }
                            else clase += ' ea-apagada';
                        }
                        return (
                            <button key={i} type="button" className={clase} disabled={Boolean(correccion)}
                                aria-pressed={!correccion && elegida === i} onClick={() => setElegida(i)}>
                                <span className="ea-opcion__letra" aria-hidden="true">{LETRA(i)}</span>
                                <span><span className="qz-solo-lector">{LETRA(i)}. </span>{opcion}{nota && <span className="ea-opcion__nota">{nota}</span>}</span>
                            </button>
                        );
                    })}
                </div>
                {!correccion && <Semaforo valor={seguridad} alCambiar={setSeguridad} bloqueado={ocupado} />}
                <Aviso>{error}</Aviso>
                <div aria-live="polite">
                    {correccion && (
                        <div className="ea-correccion" data-acierto={correccion.correct ? 'true' : 'false'}>
                            <p className="ea-correccion__titulo">
                                {correccion.correct ? t('ronda.correcto') : t('ronda.fallo', { letra: LETRA(correccion.correct_option_index) })}
                            </p>
                            <p className="ea-tablero-avance">
                                {correccion.advanced > 0 ? t('tablero.avanzais', { casilla: tablero.me.position }) : t('tablero.osQuedais', { casilla: tablero.me.position })}
                            </p>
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
                {correccion && ayuda}
                <div className="ea-acciones">
                    {!correccion
                        ? (
                            <>
                                <button type="button" className="lm-btn" disabled={falta !== null || ocupado} onClick={responder}>{t('ronda.responder')}</button>
                                {falta && <p className="ea-falta">{t(falta)}</p>}
                            </>
                        )
                        : !turno?.help_pending && <button type="button" className="lm-btn" autoFocus onClick={cerrarTurno}>{t('tablero.verTablero')}</button>}
                </div>
            </section>,
        );
    }

    // El tablero
    const calibradas = me.streak;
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
                    <p className="ea-cifra__nota">{t('tablero.racha', { n: calibradas })}</p>
                </div>
            </div>
            <Aviso>{error}</Aviso>
            {ayuda}
            <div className="ea-acciones" style={{ margin: '0 0 1.4rem' }}>
                <button type="button" className="lm-btn" disabled={ocupado || me.turns_left <= 0 || tablero.finished || Boolean(ayuda)} onClick={empezar}>{t('tablero.jugarTurno')}</button>
                {me.turns_left <= 0 && !tablero.finished && <p className="ea-falta">{me.position >= tablero.length ? t('tablero.enMetaVosotros') : t('tablero.sinTurnos')}</p>}
                <Link className="lm-btn-ghost" to="/team">{t('ronda.volver')}</Link>
            </div>
            <Camino tablero={tablero} propio={me.team_id} />
            <h2 className="qz-h2" style={{ marginTop: '1.6rem' }}>{t('tablero.equipos')}</h2>
            <Fichas tablero={tablero} propio={me.team_id} />
            <p className="qz-ayuda" style={{ marginTop: '1rem' }}>{t(tablero.mode === 'race' ? 'tablero.reglasRace' : 'tablero.reglasCoop', { limite: tablero.turn_limit })}</p>
        </section>,
    );
}
