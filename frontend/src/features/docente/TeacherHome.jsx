import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../../api';
import useCarga from '../../hooks/useCarga';
import { t, mensajeDeError } from '../../i18n';
import { Aviso, BotonConfirmar, Cargando, NombreEditable } from '../../components/ui';

// Panel del docente: sus aulas y, dentro de cada una, sus partidas.
export default function TeacherHome() {
    const { datos: aulas, error: errorCarga, cargando, recargar } = useCarga('/teacher/classrooms');
    const [error, setError] = useState('');
    const [nombreAula, setNombreAula] = useState('');

    // Ejecuta una acción contra la API, recarga la lista y muestra el error si falla
    const hacer = async (accion) => {
        setError('');
        try {
            await accion();
            recargar();
        } catch (err) {
            setError(mensajeDeError(err));
        }
    };

    const crearAula = (e) => {
        e.preventDefault();
        hacer(async () => {
            await api.post('/teacher/classrooms', { name: nombreAula });
            setNombreAula('');
        });
    };

    return (
        <div className="lm-page qz-pagina">
            <div className="lm-wrap">
                <div className="lm-plate-meta">
                    <span className="lm-fig">EDUmind · Quiz</span>
                    <span>{t('docente.fig')}</span>
                </div>
                <header className="qz-cabecera">
                    <p className="lm-kicker">{t('docente.kicker')}</p>
                    <h1 className="lm-display">{t('docente.titulo')}</h1>
                    <p className="lm-tagline" style={{ maxWidth: '60ch' }}>{t('docente.entrada')}</p>
                    <p style={{ margin: '.9rem 0 0' }}><Link to="/teacher/account">{t('docente.irACuenta')}</Link></p>
                </header>

                <Aviso>{error || errorCarga}</Aviso>
                {cargando && <Cargando />}

                {aulas && aulas.length === 0 && <p className="qz-vacio">{t('docente.sinAulas')}</p>}

                {aulas && aulas.map((aula, i) => (
                    <section key={aula.id} className="lm-section qz-seccion" aria-labelledby={`aula-${aula.id}`}>
                        <span className="lm-num" aria-hidden="true">{String(i + 1).padStart(2, '0')}</span>
                        <div className="lm-sec-body">
                            <h2 id={`aula-${aula.id}`}>{aula.name}</h2>
                            {aula.proposals.length === 0
                                ? <p className="qz-vacio">{t('docente.sinPartidas')}</p>
                                : (
                                    <ul className="qz-filas">
                                        {aula.proposals.map((p) => (
                                            <li key={p.id} className="qz-fila">
                                                <Link className="qz-fila__titulo" to={`/teacher/game/${p.id}`}>{p.name}</Link>
                                                <span className="qz-datos">
                                                    <span className="qz-dato">{t('docente.nEquipos', { n: p.teams })}</span>
                                                    <span className="qz-dato">{t('docente.nAreas', { n: p.areas })}</span>
                                                    {p.pending > 0 && <span className="qz-marca qz-marca--pending">{t('docente.nPendientes', { n: p.pending })}</span>}
                                                    {p.archived && <span className="qz-marca qz-marca--rejected">{t('partida.archivada')}</span>}
                                                </span>
                                            </li>
                                        ))}
                                    </ul>
                                )}
                            <NuevaPartida aulaId={aula.id} hacer={hacer} />
                            <div className="qz-acciones" style={{ marginTop: '1rem' }}>
                                <NombreEditable valor={aula.name} etiqueta={t('docente.nombreAula')}
                                    onGuardar={(name) => hacer(() => api.put(`/teacher/classrooms/${aula.id}`, { name }))} />
                                <BotonConfirmar className="lm-btn-ghost qz-mini qz-peligro" pregunta={t('docente.borrarAulaPregunta', { nombre: aula.name })}
                                    onConfirmar={() => hacer(() => api.delete(`/teacher/classrooms/${aula.id}`))}>
                                    {t('docente.borrarAula')}
                                </BotonConfirmar>
                            </div>
                        </div>
                    </section>
                ))}

                <section className="qz-seccion" aria-labelledby="nueva-aula">
                    <h2 id="nueva-aula" className="lm-sub">{t('docente.nuevaAula')}</h2>
                    <form className="qz-enlinea" onSubmit={crearAula} style={{ maxWidth: '520px' }}>
                        <input className="lm-input" aria-label={t('docente.nombreAula')} placeholder={t('docente.nombreAulaEj')}
                            value={nombreAula} maxLength={60} required onChange={(e) => setNombreAula(e.target.value)} />
                        <button type="submit" className="lm-btn">{t('docente.crearAula')}</button>
                    </form>
                </section>
            </div>
        </div>
    );
}

// Formulario plegado para crear una partida dentro de un aula
function NuevaPartida({ aulaId, hacer }) {
    const inicial = { name: '', min_questions: 5, num_options: 4, questions_per_round: 10 };
    const [f, setF] = useState(inicial);
    const [abierto, setAbierto] = useState(false);
    const cambiar = (campo) => (e) => setF({ ...f, [campo]: e.target.value });
    const id = (campo) => `np-${aulaId}-${campo}`;

    const enviar = (e) => {
        e.preventDefault();
        hacer(async () => {
            await api.post('/teacher/proposals', {
                name: f.name, classroom_id: aulaId,
                min_questions: Number(f.min_questions), num_options: Number(f.num_options), questions_per_round: Number(f.questions_per_round),
            });
            setF(inicial);
            setAbierto(false);
        });
    };

    return (
        <details className="qz-desplegable" open={abierto} onToggle={(e) => setAbierto(e.currentTarget.open)}>
            <summary>{t('docente.nuevaPartida')}</summary>
            <form className="qz-form" onSubmit={enviar}>
                <div>
                    <label className="lm-label" htmlFor={id('name')}>{t('partida.nombre')}</label>
                    <input id={id('name')} className="lm-input" value={f.name} maxLength={60} required placeholder={t('partida.nombreEj')} onChange={cambiar('name')} />
                </div>
                <div className="qz-campos">
                    <div>
                        <label className="lm-label" htmlFor={id('min')}>{t('partida.minimo')}</label>
                        <input id={id('min')} className="lm-input" type="number" min={1} max={50} required value={f.min_questions} onChange={cambiar('min_questions')} />
                    </div>
                    <div>
                        <label className="lm-label" htmlFor={id('opc')}>{t('partida.opciones')}</label>
                        <input id={id('opc')} className="lm-input" type="number" min={2} max={6} required value={f.num_options} onChange={cambiar('num_options')} aria-describedby={id('opc-ayuda')} />
                    </div>
                    <div>
                        <label className="lm-label" htmlFor={id('ronda')}>{t('partida.porRonda')}</label>
                        <input id={id('ronda')} className="lm-input" type="number" min={1} max={50} required value={f.questions_per_round} onChange={cambiar('questions_per_round')} />
                    </div>
                </div>
                <p className="qz-ayuda" id={id('opc-ayuda')}>{t('partida.opcionesAyuda')}</p>
                <div><button type="submit" className="lm-btn">{t('docente.crearPartida')}</button></div>
            </form>
        </details>
    );
}
