import React, { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import api from '../../api';
import useCarga from '../../hooks/useCarga';
import { t, mensajeDeError, idioma as idiomaApp, IDIOMAS } from '../../i18n';
import { Aviso, BotonConfirmar, Cargando, NombreEditable } from '../../components/ui';
import Revision from './Revision';
import Datos from './Datos';
import HojasEquipo from './HojasEquipo';
import TableroDocente from './TableroDocente';
import Valoraciones from '../../components/Valoraciones';

// Todo lo de una partida: revisión de preguntas, áreas, equipos con su PIN y ajustes.
export default function GameAdmin() {
    const { id } = useParams();
    const navigate = useNavigate();
    const { datos: partida, error: errorCarga, cargando, recargar } = useCarga(`/teacher/proposals/${id}`);
    const [error, setError] = useState('');

    const hacer = async (accion) => {
        setError('');
        try {
            await accion();
            recargar();
        } catch (err) {
            setError(mensajeDeError(err));
        }
    };

    if (cargando) return <div className="lm-page qz-pagina"><div className="lm-wrap"><Cargando /></div></div>;
    if (!partida) {
        return (
            <div className="lm-page qz-pagina"><div className="lm-wrap">
                <p className="qz-miga" style={{ paddingTop: '1.5rem' }}><Link to="/teacher/dashboard">← {t('docente.volver')}</Link></p>
                <Aviso>{errorCarga}</Aviso>
            </div></div>
        );
    }

    return (
        <div className="lm-page qz-pagina">
            <div className="lm-wrap">
                <div className="lm-plate-meta qz-no-imprimir">
                    <span className="lm-fig">EDUmind · Quiz</span>
                    <span>{t('partida.fig')}</span>
                </div>
                <header className="qz-cabecera">
                    <p className="qz-miga"><Link to="/teacher/dashboard">← {t('docente.volver')}</Link> · {partida.classroom_name}</p>
                    <h1 className="lm-display">{partida.name}</h1>
                    <div className="lm-metas">
                        <span>{partida.ready ? t('partida.lista') : t('partida.noLista')}</span>
                        <span>{t('partida.metaOpciones', { n: partida.num_options })}</span>
                        <span>{t('partida.metaMinimo', { n: partida.min_questions })}</span>
                        <span>{t('partida.metaRonda', { n: partida.questions_per_round })}</span>
                        {partida.seconds_per_question > 0 && <span>{t('partida.metaTiempo', { n: partida.seconds_per_question })}</span>}
                        {partida.archived && <span>{t('partida.archivada')}</span>}
                    </div>
                    <div className="qz-acciones qz-no-imprimir" style={{ marginTop: '1.1rem' }}>
                        <Link className="lm-btn" to={`/teacher/game/${partida.id}/scoreboard`}>{t('partida.verMarcador')}</Link>
                    </div>
                </header>

                <Aviso>{error || errorCarga}</Aviso>

                <Seccion num="01" titulo={t('revision.titulo')} id="sec-revision">
                    <Revision partidaId={partida.id} recuento={partida.counts} alCambiar={recargar} />
                </Seccion>

                <Seccion num="02" titulo={t('valorar.tituloDocente')} id="sec-valoraciones">
                    <ValoracionesDocente partidaId={partida.id} />
                </Seccion>

                <Seccion num="03" titulo={t('tablero.titulo')} id="sec-tablero">
                    <TableroDocente partida={partida} />
                </Seccion>

                <Seccion num="04" titulo={t('areas.titulo')} id="sec-areas">
                    <Areas partida={partida} hacer={hacer} />
                </Seccion>

                <Seccion num="05" titulo={t('equipos.titulo')} id="sec-equipos">
                    <Equipos partida={partida} hacer={hacer} />
                </Seccion>

                <Seccion num="06" titulo={t('datos.titulo')} id="sec-datos">
                    <Datos partida={partida} alCambiar={recargar} />
                </Seccion>

                <Seccion num="07" titulo={t('ajustes.titulo')} id="sec-ajustes">
                    <Ajustes partida={partida} hacer={hacer} alBorrar={() => navigate('/teacher/dashboard')} setError={setError} />
                </Seccion>
            </div>
        </div>
    );
}

// Qué opinan los equipos de las preguntas: las más señaladas como confusas, primero
function ValoracionesDocente({ partidaId }) {
    const { datos, error, cargando } = useCarga(`/teacher/proposals/${partidaId}/ratings`);
    return (
        <>
            <p className="qz-texto">{t('valorar.textoDocente')}</p>
            <Aviso>{error}</Aviso>
            {cargando && <Cargando />}
            {datos && datos.length === 0 && <p className="qz-vacio">{t('valorar.ningunaDocente')}</p>}
            {datos?.length > 0 && <Valoraciones filas={datos} conAutor />}
        </>
    );
}

function Seccion({ num, titulo, id, children }) {
    return (
        <section className="lm-section qz-seccion qz-no-imprimir" aria-labelledby={id}>
            <span className="lm-num" aria-hidden="true">{num}</span>
            <div className="lm-sec-body">
                <h2 id={id}>{titulo}</h2>
                {children}
            </div>
        </section>
    );
}

function Areas({ partida, hacer }) {
    const [nombre, setNombre] = useState('');
    const crear = (e) => {
        e.preventDefault();
        hacer(async () => {
            await api.post('/teacher/areas', { name: nombre, proposal_id: partida.id });
            setNombre('');
        });
    };
    return (
        <>
            <p className="qz-texto">{t('areas.entrada', { n: partida.min_questions })}</p>
            {partida.areas.length === 0 ? <p className="qz-vacio">{t('areas.ninguna')}</p> : (
                <ul className="qz-filas">
                    {partida.areas.map((a) => (
                        <li key={a.id} className="qz-fila">
                            <span className="qz-fila__titulo">{a.name}</span>
                            <span className="qz-datos" style={{ alignItems: 'center' }}>
                                <span className="qz-dato">{t('areas.aprobadas', { n: a.approved, total: a.required })}</span>
                                <span className={`qz-marca qz-marca--${a.ready ? 'lista' : 'falta'}`}>{a.ready ? t('areas.lista') : t('areas.falta', { n: a.required - a.approved })}</span>
                            </span>
                            <span className="qz-acciones">
                                <NombreEditable valor={a.name} etiqueta={t('areas.nombre')} onGuardar={(name) => hacer(() => api.put(`/teacher/areas/${a.id}`, { name }))} />
                                <BotonConfirmar className="lm-btn-ghost qz-mini qz-peligro" pregunta={t('areas.borrarPregunta', { nombre: a.name })}
                                    onConfirmar={() => hacer(() => api.delete(`/teacher/areas/${a.id}`))}>{t('comun.borrar')}</BotonConfirmar>
                            </span>
                        </li>
                    ))}
                </ul>
            )}
            <form className="qz-enlinea" onSubmit={crear} style={{ maxWidth: '520px', marginTop: '1rem' }}>
                <input className="lm-input" aria-label={t('areas.nombre')} placeholder={t('areas.nombreEj')} value={nombre} maxLength={60} required onChange={(e) => setNombre(e.target.value)} />
                <button type="submit" className="lm-btn">{t('areas.anadir')}</button>
            </form>
        </>
    );
}

function Equipos({ partida, hacer }) {
    const [nombre, setNombre] = useState('');
    const crear = (e) => {
        e.preventDefault();
        hacer(async () => {
            await api.post('/teacher/teams', { name: nombre, proposal_id: partida.id });
            setNombre('');
        });
    };
    // Las hojas de los equipos solo se ven al imprimir (ver quiz.css), en el idioma elegido
    const [idiomaHojas, setIdiomaHojas] = useState(idiomaApp);
    const imprimir = () => {
        document.body.classList.add('qz-imprimiendo-hojas');
        window.addEventListener('afterprint', () => document.body.classList.remove('qz-imprimiendo-hojas'), { once: true });
        window.print();
    };
    return (
        <>
            <p className="qz-texto">{t('equipos.entrada')}</p>
            {partida.teams.length === 0 ? <p className="qz-vacio">{t('equipos.ninguno')}</p> : (
                <div style={{ overflowX: 'auto' }}>
                    <table className="lm-table">
                        <thead>
                            <tr>
                                <th scope="col">{t('equipos.equipo')}</th>
                                <th scope="col">{t('equipos.pin')}</th>
                                <th scope="col">{t('equipos.propuestas')}</th>
                                <th scope="col">{t('equipos.rondas')}</th>
                                <th scope="col"><span className="qz-solo-lector">{t('comun.acciones')}</span></th>
                            </tr>
                        </thead>
                        <tbody>
                            {partida.teams.map((e) => (
                                <tr key={e.id}>
                                    <th scope="row" style={{ fontFamily: 'var(--lm-display)', fontSize: '1rem', textTransform: 'none', letterSpacing: 0, color: 'var(--lm-ink)', borderBottom: '1px solid var(--lm-rule)' }}>{e.name}</th>
                                    <td><span className="qz-pin">{e.pin}</span></td>
                                    <td>{t('equipos.propuestasDato', { aprobadas: e.approved, total: e.proposed })}</td>
                                    <td>{e.rounds}</td>
                                    <td>
                                        <span className="qz-acciones">
                                            <NombreEditable valor={e.name} etiqueta={t('equipos.nombre')} onGuardar={(name) => hacer(() => api.put(`/teacher/teams/${e.id}`, { name }))} />
                                            <BotonConfirmar className="lm-btn-ghost qz-mini" pregunta={t('equipos.nuevoPinPregunta', { nombre: e.name })}
                                                onConfirmar={() => hacer(() => api.post(`/teacher/teams/${e.id}/pin`))}>{t('equipos.nuevoPin')}</BotonConfirmar>
                                            <BotonConfirmar className="lm-btn-ghost qz-mini qz-peligro" pregunta={t('equipos.borrarPregunta', { nombre: e.name })}
                                                onConfirmar={() => hacer(() => api.delete(`/teacher/teams/${e.id}`))}>{t('comun.borrar')}</BotonConfirmar>
                                        </span>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
            <div className="qz-acciones" style={{ marginTop: '1rem' }}>
                <form className="qz-enlinea" onSubmit={crear} style={{ flex: '1 1 320px', maxWidth: '520px' }}>
                    <input className="lm-input" aria-label={t('equipos.nombre')} placeholder={t('equipos.nombreEj')} value={nombre} maxLength={60} required onChange={(e) => setNombre(e.target.value)} />
                    <button type="submit" className="lm-btn">{t('equipos.anadir')}</button>
                </form>
            </div>
            {partida.teams.length > 0 && (
                <div className="qz-imprimir-hojas">
                    <h3 className="lm-sub">{t('equipos.hojasTitulo')}</h3>
                    <p className="qz-texto">{t('equipos.hojasTexto')}</p>
                    <div className="qz-acciones">
                        <label className="lm-label" htmlFor="eq-idioma-hojas" style={{ margin: 0 }}>{t('equipos.hojasIdioma')}</label>
                        <select id="eq-idioma-hojas" className="lm-select" style={{ width: 'auto' }} value={idiomaHojas} onChange={(e) => setIdiomaHojas(e.target.value)}>
                            {IDIOMAS.map((i) => <option key={i.codigo} value={i.codigo} lang={i.codigo}>{i.nombre}</option>)}
                        </select>
                        <button type="button" className="lm-btn-ghost" onClick={imprimir}>{t('equipos.imprimir')}</button>
                    </div>
                </div>
            )}
            {partida.teams.length > 0 && <HojasEquipo partida={partida} idioma={idiomaHojas} />}
        </>
    );
}

function Ajustes({ partida, hacer, alBorrar, setError }) {
    const [f, setF] = useState({ name: partida.name, min_questions: partida.min_questions, questions_per_round: partida.questions_per_round, seconds_per_question: partida.seconds_per_question ?? 0 });
    const [guardado, setGuardado] = useState(false);
    const cambiar = (campo) => (e) => { setGuardado(false); setF({ ...f, [campo]: e.target.value }); };

    const guardar = (e) => {
        e.preventDefault();
        hacer(async () => {
            await api.put(`/teacher/proposals/${partida.id}`, {
                name: f.name, min_questions: Number(f.min_questions), questions_per_round: Number(f.questions_per_round),
                seconds_per_question: Number(f.seconds_per_question),
            });
            setGuardado(true);
        });
    };
    const borrar = async () => {
        try {
            await api.delete(`/teacher/proposals/${partida.id}`);
            alBorrar();
        } catch (err) {
            setError(mensajeDeError(err));
        }
    };

    return (
        <>
            <form className="qz-form" onSubmit={guardar}>
                <div>
                    <label className="lm-label" htmlFor="aj-nombre">{t('partida.nombre')}</label>
                    <input id="aj-nombre" className="lm-input" value={f.name} maxLength={60} required onChange={cambiar('name')} />
                </div>
                <div className="qz-campos">
                    <div>
                        <label className="lm-label" htmlFor="aj-min">{t('partida.minimo')}</label>
                        <input id="aj-min" className="lm-input" type="number" min={1} max={50} required value={f.min_questions} onChange={cambiar('min_questions')} />
                    </div>
                    <div>
                        <label className="lm-label" htmlFor="aj-ronda">{t('partida.porRonda')}</label>
                        <input id="aj-ronda" className="lm-input" type="number" min={1} max={50} required value={f.questions_per_round} onChange={cambiar('questions_per_round')} />
                    </div>
                </div>
                <div>
                    <label className="lm-label" htmlFor="aj-tiempo">{t('ajustes.tiempo')}</label>
                    <select id="aj-tiempo" className="lm-select" style={{ width: 'auto' }} value={f.seconds_per_question} onChange={cambiar('seconds_per_question')} aria-describedby="aj-tiempo-ayuda">
                        {[0, 30, 60, 90].map((s) => <option key={s} value={s}>{s ? t('ajustes.segundos', { n: s }) : t('ajustes.sinTiempo')}</option>)}
                    </select>
                    <p id="aj-tiempo-ayuda" className="qz-ayuda">{t('ajustes.tiempoAyuda')}</p>
                </div>
                <p className="qz-ayuda">{t('ajustes.opcionesFijas', { n: partida.num_options })}</p>
                <div className="qz-acciones">
                    <button type="submit" className="lm-btn">{t('comun.guardar')}</button>
                    {guardado && <span role="status" className="qz-dato">{t('comun.guardado')}</span>}
                </div>
            </form>

            <h3 className="lm-sub">{t('ajustes.archivarTitulo')}</h3>
            <p className="qz-texto">{partida.archived ? t('ajustes.archivadaTexto') : t('ajustes.archivarTexto')}</p>
            <button type="button" className="lm-btn-ghost" onClick={() => hacer(() => api.put(`/teacher/proposals/${partida.id}`, { archived: !partida.archived }))}>
                {partida.archived ? t('ajustes.reabrir') : t('ajustes.archivar')}
            </button>

            <h3 className="lm-sub">{t('ajustes.borrarTitulo')}</h3>
            <p className="qz-texto">{t('ajustes.borrarTexto')}</p>
            <BotonConfirmar pregunta={t('ajustes.borrarPregunta', { nombre: partida.name })} onConfirmar={borrar}>{t('ajustes.borrar')}</BotonConfirmar>
        </>
    );
}
