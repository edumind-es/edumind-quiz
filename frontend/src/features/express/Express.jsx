import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { t } from '../../i18n';
import { Aviso } from '../../components/ui';

const LETRA = (i) => String.fromCharCode(65 + i);
const MAX_BYTES_FICHERO = 2 * 1024 * 1024;
const MAX_EQUIPOS = 8;

// Lee un fichero «edumind-quiz» y se queda con las preguntas que se pueden jugar
function preguntasDe(contenido) {
    if (contenido?.format !== 'edumind-quiz' || !Array.isArray(contenido.questions)) return null;
    return contenido.questions
        .filter((q) => (q.status === undefined || q.status === null || q.status === 'validated')
            && typeof q.text === 'string' && q.text.trim()
            && Array.isArray(q.options) && q.options.length >= 2 && q.options.length <= 6
            && q.options.every((o) => typeof o === 'string' && o.trim())
            && Number.isInteger(q.correct_option_index) && q.correct_option_index >= 0 && q.correct_option_index < q.options.length)
        .map((q) => ({
            area: typeof q.area === 'string' ? q.area : '',
            text: q.text.trim(),
            options: q.options.map((o) => o.trim()),
            correct_option_index: q.correct_option_index,
            explanation: typeof q.explanation === 'string' ? q.explanation : null,
        }));
}

const barajar = (lista) => {
    const copia = [...lista];
    for (let i = copia.length - 1; i > 0; i -= 1) {
        const j = Math.floor(Math.random() * (i + 1));
        [copia[i], copia[j]] = [copia[j], copia[i]];
    }
    return copia;
};

// Partida Express: sin cuenta ni servidor. El docente carga o escribe un banco de
// preguntas y juega proyectando. Todo vive en esta pestaña: al cerrarla, desaparece.
export default function Express() {
    const [fase, setFase] = useState('preparar');           // preparar | jugar | final
    const [banco, setBanco] = useState([]);
    const [equipos, setEquipos] = useState(['', '']);
    const [cuantas, setCuantas] = useState(10);
    const [error, setError] = useState('');
    const [aviso, setAviso] = useState('');
    // Durante la partida
    const [ronda, setRonda] = useState([]);
    const [indice, setIndice] = useState(0);
    const [revelada, setRevelada] = useState(false);
    const [aciertan, setAciertan] = useState([]);          // índices de equipos que aciertan la pregunta actual
    const [puntos, setPuntos] = useState([]);

    // Con la partida en marcha, el navegador pide confirmación antes de cerrar o recargar
    useEffect(() => {
        if (fase !== 'jugar') return undefined;
        const avisar = (e) => { e.preventDefault(); e.returnValue = ''; };
        window.addEventListener('beforeunload', avisar);
        return () => window.removeEventListener('beforeunload', avisar);
    }, [fase]);

    const cargarFichero = async (e) => {
        const elegido = e.target.files?.[0];
        e.target.value = '';
        if (!elegido) return;
        setError(''); setAviso('');
        if (elegido.size > MAX_BYTES_FICHERO) { setError(t('datos.demasiadoGrande')); return; }
        let nuevas = null;
        try { nuevas = preguntasDe(JSON.parse(await elegido.text())); } catch { /* no es JSON */ }
        if (!nuevas) { setError(t('express.noEsBanco')); return; }
        if (nuevas.length === 0) { setError(t('express.bancoVacio')); return; }
        setBanco((actual) => [...actual, ...nuevas]);
        setAviso(t('express.cargadas', { n: nuevas.length }));
    };

    const guardarBanco = () => {
        const fichero = new Blob([JSON.stringify({ format: 'edumind-quiz', version: 1, kind: 'bank', questions: banco }, null, 2)], { type: 'application/json' });
        const enlace = document.createElement('a');
        enlace.href = URL.createObjectURL(fichero);
        enlace.download = 'banco-express.json';
        document.body.appendChild(enlace);
        enlace.click();
        enlace.remove();
        setTimeout(() => URL.revokeObjectURL(enlace.href), 1000);
    };

    const nombres = equipos.map((nombre, i) => nombre.trim() || t('express.equipoN', { n: i + 1 }));
    const total = Math.max(1, Math.min(Number(cuantas) || 1, banco.length));

    const empezar = () => {
        setRonda(barajar(banco).slice(0, total));
        setPuntos(equipos.map(() => 0));
        setIndice(0); setRevelada(false); setAciertan([]);
        setError(''); setAviso('');
        setFase('jugar');
        window.scrollTo({ top: 0 });
    };

    const siguiente = () => {
        const nuevos = puntos.map((p, i) => p + (aciertan.includes(i) ? 1 : 0));
        setPuntos(nuevos);
        setRevelada(false); setAciertan([]);
        if (indice + 1 >= ronda.length) setFase('final');
        else setIndice(indice + 1);
        window.scrollTo({ top: 0 });
    };

    const alternar = (i) => setAciertan((actual) => (actual.includes(i) ? actual.filter((x) => x !== i) : [...actual, i]));

    // ---------------- Preparar ---------------- //
    if (fase === 'preparar') {
        const areas = [...new Set(banco.map((q) => q.area).filter(Boolean))];
        return (
            <div className="lm-page qz-pagina">
                <div className="lm-wrap">
                    <div className="lm-plate-meta">
                        <span className="lm-fig">EDUmind · Quiz</span>
                        <span>{t('express.fig')}</span>
                    </div>
                    <header className="qz-cabecera">
                        <p className="lm-kicker">{t('portada.express')}</p>
                        <h1 className="lm-display">{t('express.titulo')}</h1>
                        <p className="lm-tagline" style={{ maxWidth: '62ch' }}>{t('express.entrada')}</p>
                    </header>
                    <Aviso>{error}</Aviso>
                    <Aviso tipo="aviso">{aviso}</Aviso>

                    <section className="lm-section qz-seccion" aria-labelledby="ex-banco">
                        <span className="lm-num" aria-hidden="true">01</span>
                        <div className="lm-sec-body">
                            <h2 id="ex-banco">{t('express.banco')}</h2>
                            <p className="qz-texto">
                                {banco.length === 0 ? t('express.sinPreguntas') : t('express.hayPreguntas', { n: banco.length })}
                                {areas.length > 0 && ` ${t('express.areas', { lista: areas.join(', ') })}`}
                            </p>
                            <div className="qz-acciones">
                                <input id="ex-fichero" type="file" accept="application/json,.json" className="qz-solo-lector" onChange={cargarFichero} />
                                <label htmlFor="ex-fichero" className="lm-btn-ghost" style={{ cursor: 'pointer' }}>{t('express.cargar')}</label>
                                {banco.length > 0 && <button type="button" className="lm-btn-ghost" onClick={guardarBanco}>{t('express.guardar')}</button>}
                                {banco.length > 0 && <button type="button" className="lm-btn-ghost qz-peligro" onClick={() => { setBanco([]); setAviso(''); }}>{t('express.vaciar')}</button>}
                            </div>
                            <NuevaPregunta alAnadir={(q) => { setBanco((actual) => [...actual, q]); setAviso(t('express.anadida')); }} />
                        </div>
                    </section>

                    <section className="lm-section qz-seccion" aria-labelledby="ex-equipos">
                        <span className="lm-num" aria-hidden="true">02</span>
                        <div className="lm-sec-body">
                            <h2 id="ex-equipos">{t('equipos.titulo')}</h2>
                            <p className="qz-texto">{t('express.equiposTexto')}</p>
                            <div className="qz-form">
                                {equipos.map((nombre, i) => (
                                    <div key={i} className="qz-enlinea">
                                        <input className="lm-input" aria-label={t('express.equipoN', { n: i + 1 })} placeholder={t('express.equipoN', { n: i + 1 })}
                                            value={nombre} maxLength={40} onChange={(e) => setEquipos(equipos.map((x, j) => (j === i ? e.target.value : x)))} />
                                        {equipos.length > 1 && (
                                            <button type="button" className="lm-btn-ghost qz-mini" aria-label={t('express.quitarEquipoN', { n: i + 1 })} onClick={() => setEquipos(equipos.filter((_, j) => j !== i))}>{t('express.quitar')}</button>
                                        )}
                                    </div>
                                ))}
                                {equipos.length < MAX_EQUIPOS && <div><button type="button" className="lm-btn-ghost" onClick={() => setEquipos([...equipos, ''])}>{t('equipos.anadir')}</button></div>}
                            </div>
                        </div>
                    </section>

                    <section className="lm-section qz-seccion" aria-labelledby="ex-jugar">
                        <span className="lm-num" aria-hidden="true">03</span>
                        <div className="lm-sec-body">
                            <h2 id="ex-jugar">{t('express.jugar')}</h2>
                            <div className="qz-form" style={{ maxWidth: '260px' }}>
                                <div>
                                    <label className="lm-label" htmlFor="ex-cuantas">{t('partida.porRonda')}</label>
                                    <input id="ex-cuantas" className="lm-input" type="number" min={1} max={Math.max(1, banco.length)} value={cuantas} onChange={(e) => setCuantas(e.target.value)} />
                                </div>
                            </div>
                            <div className="qz-acciones" style={{ marginTop: '1rem' }}>
                                <button type="button" className="lm-btn" disabled={banco.length === 0} onClick={empezar}>{t('express.empezar')}</button>
                                <Link className="lm-btn-ghost" to="/">{t('nav.inicio')}</Link>
                            </div>
                        </div>
                    </section>
                </div>
            </div>
        );
    }

    // ---------------- Final ---------------- //
    if (fase === 'final') {
        const tabla = nombres.map((nombre, i) => ({ nombre, puntos: puntos[i] })).sort((a, b) => b.puntos - a.puntos);
        return (
            <div className="lm-page qz-marcador" data-lm-theme="noche">
                <div className="lm-wrap" style={{ maxWidth: '1280px' }}>
                    <header className="qz-cabecera">
                        <p className="lm-kicker">{t('portada.express')}</p>
                        <h1 className="lm-display">{t('express.resultado')}</h1>
                    </header>
                    <table className="lm-table">
                        <caption className="qz-solo-lector">{t('marcador.titulo')}</caption>
                        <thead><tr><th scope="col">{t('marcador.puesto')}</th><th scope="col">{t('marcador.equipo')}</th><th scope="col">{t('express.aciertos')}</th></tr></thead>
                        <tbody>
                            {tabla.map((fila, i) => (
                                <tr key={fila.nombre + i}>
                                    <td className="qz-marcador__puesto">{tabla.findIndex((f) => f.puntos === fila.puntos) + 1}</td>
                                    <td className="qz-marcador__equipo">{fila.nombre}</td>
                                    <td>{fila.puntos} / {ronda.length}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                    <div className="qz-acciones" style={{ marginTop: '1.6rem' }}>
                        <button type="button" className="lm-btn" onClick={empezar}>{t('express.otra')}</button>
                        <button type="button" className="lm-btn-ghost" onClick={() => setFase('preparar')}>{t('express.volver')}</button>
                    </div>
                </div>
            </div>
        );
    }

    // ---------------- Jugar ---------------- //
    const pregunta = ronda[indice];
    return (
        <div className="lm-page qz-marcador qz-express" data-lm-theme="noche">
            <div className="lm-wrap" style={{ maxWidth: '1280px', paddingTop: '1.2rem' }}>
                <div className="qz-pregunta__cab">
                    <span className="qz-dato">{t('ronda.preguntaN', { n: indice + 1, total: ronda.length })}{pregunta.area ? ` · ${pregunta.area}` : ''}</span>
                    <button type="button" className="lm-btn-ghost qz-mini" onClick={() => setFase('preparar')}>{t('express.terminar')}</button>
                </div>
                <h1 className="qz-enunciado qz-express__enunciado">{pregunta.text}</h1>
                <ol className="qz-express__opciones">
                    {pregunta.options.map((opcion, i) => (
                        <li key={i} className={revelada && i === pregunta.correct_option_index ? 'qz-express__correcta' : undefined}>
                            <b aria-hidden="true">{LETRA(i)}</b>
                            <span>{opcion}{revelada && i === pregunta.correct_option_index && <span className="qz-solo-lector"> — {t('revision.correcta')}</span>}</span>
                        </li>
                    ))}
                </ol>

                <div aria-live="polite">
                    {revelada && (
                        <>
                            <p className="qz-express__solucion">{t('express.laCorrecta', { letra: LETRA(pregunta.correct_option_index) })}</p>
                            {pregunta.explanation && <p className="qz-texto" style={{ fontSize: '1.2rem', maxWidth: '70ch' }}>{pregunta.explanation}</p>}
                        </>
                    )}
                </div>

                {!revelada ? (
                    <div className="qz-acciones" style={{ marginTop: '1.4rem' }}>
                        <button type="button" className="lm-btn" onClick={() => setRevelada(true)}>{t('express.mostrar')}</button>
                    </div>
                ) : (
                    <>
                        <fieldset className="qz-grupo" style={{ marginTop: '1.4rem' }}>
                            <legend className="lm-sub">{t('express.quienAcierta')}</legend>
                            <div className="qz-acciones">
                                {nombres.map((nombre, i) => (
                                    <button key={i} type="button" className="lm-btn-ghost qz-express__equipo" aria-pressed={aciertan.includes(i)} onClick={() => alternar(i)}>
                                        {nombre} · {puntos[i] + (aciertan.includes(i) ? 1 : 0)}
                                    </button>
                                ))}
                            </div>
                        </fieldset>
                        <div className="qz-acciones" style={{ marginTop: '1.4rem' }}>
                            <button type="button" className="lm-btn" onClick={siguiente}>{indice + 1 >= ronda.length ? t('ronda.verResultado') : t('ronda.siguiente')}</button>
                        </div>
                    </>
                )}
            </div>
        </div>
    );
}

// Formulario plegado para escribir una pregunta a mano
function NuevaPregunta({ alAnadir }) {
    const vacia = { area: '', text: '', options: ['', '', '', ''], correcta: 0, explanation: '' };
    const [f, setF] = useState(vacia);
    const [error, setError] = useState('');

    const anadir = (e) => {
        e.preventDefault();
        const opciones = f.options.map((o) => o.trim()).filter(Boolean);
        const correcta = f.options[f.correcta].trim();
        if (opciones.length < 2) { setError(t('express.faltanOpciones')); return; }
        if (!correcta) { setError(t('express.correctaVacia')); return; }
        if (new Set(opciones.map((o) => o.toLowerCase())).size !== opciones.length) { setError(t('pregunta.repetidas')); return; }
        setError('');
        alAnadir({ area: f.area.trim(), text: f.text.trim(), options: opciones, correct_option_index: opciones.indexOf(correcta), explanation: f.explanation.trim() || null });
        setF({ ...vacia, area: f.area });
    };

    return (
        <details className="qz-desplegable">
            <summary>{t('express.escribir')}</summary>
            <form className="qz-form" onSubmit={anadir}>
                <Aviso>{error}</Aviso>
                <div>
                    <label className="lm-label" htmlFor="ex-area">{t('express.areaOpcional')}</label>
                    <input id="ex-area" className="lm-input" maxLength={60} value={f.area} onChange={(e) => setF({ ...f, area: e.target.value })} />
                </div>
                <div>
                    <label className="lm-label" htmlFor="ex-texto">{t('pregunta.enunciado')}</label>
                    <textarea id="ex-texto" className="lm-textarea" minLength={3} maxLength={500} required value={f.text} onChange={(e) => setF({ ...f, text: e.target.value })} />
                </div>
                <fieldset className="qz-grupo" style={{ display: 'grid', gap: '.6rem' }}>
                    <legend className="lm-label">{t('express.opcionesTexto')}</legend>
                    {f.options.map((opcion, i) => (
                        <div key={i} className="qz-opcion-edit">
                            <input className="lm-input" aria-label={t('pregunta.opcionN', { letra: LETRA(i) })} placeholder={t('pregunta.opcionN', { letra: LETRA(i) })} maxLength={200}
                                value={opcion} onChange={(e) => setF({ ...f, options: f.options.map((o, j) => (j === i ? e.target.value : o)) })} />
                            <button type="button" className="lm-btn-ghost qz-marcar qz-mini" aria-pressed={f.correcta === i} onClick={() => setF({ ...f, correcta: i })}>
                                {f.correcta === i ? t('pregunta.esLaCorrecta') : t('pregunta.marcarCorrecta')}
                            </button>
                        </div>
                    ))}
                </fieldset>
                <div>
                    <label className="lm-label" htmlFor="ex-exp">{t('pregunta.explicacion')}</label>
                    <textarea id="ex-exp" className="lm-textarea" maxLength={1000} value={f.explanation} onChange={(e) => setF({ ...f, explanation: e.target.value })} />
                </div>
                <div><button type="submit" className="lm-btn">{t('express.anadir')}</button></div>
            </form>
        </details>
    );
}
