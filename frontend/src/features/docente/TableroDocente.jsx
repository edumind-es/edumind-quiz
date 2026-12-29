import React, { useState } from 'react';
import api from '../../api';
import useCarga from '../../hooks/useCarga';
import { t, mensajeDeError } from '../../i18n';
import { Aviso, BotonConfirmar, Cargando } from '../../components/ui';
import Camino, { Fichas, Resultado } from '../../components/Camino';

const INICIAL = { mode: 'race', advance: 2, length: 30, turns_per_session: 3, turn_limit: 15 };

// Tablero de los Cinco Mundos desde el panel del docente: crearlo, marcar sesiones y seguirlo.
// Se recarga solo cada 15 s para ver cómo avanzan las fichas.
export default function TableroDocente({ partida }) {
    const url = `/teacher/proposals/${partida.id}/board`;
    const { datos, error: errorCarga, cargando, recargar } = useCarga(url, { cadaMs: 15000 });
    const [f, setF] = useState(INICIAL);
    const [error, setError] = useState('');
    const [ocupado, setOcupado] = useState(false);
    const cambiar = (campo) => (e) => setF({ ...f, [campo]: e.target.value });

    const hacer = async (accion) => {
        setOcupado(true);
        setError('');
        try {
            await accion();
            recargar();
        } catch (err) {
            setError(mensajeDeError(err));
        } finally {
            setOcupado(false);
        }
    };

    const crear = (e) => {
        e.preventDefault();
        hacer(() => api.post(url, {
            mode: f.mode, advance: Number(f.advance), length: Number(f.length),
            turns_per_session: Number(f.turns_per_session), turn_limit: Number(f.turn_limit),
        }));
    };

    const tablero = datos?.board;
    return (
        <>
            <p className="qz-texto">{t('tablero.textoDocente')}</p>
            <Aviso>{error || errorCarga}</Aviso>
            {cargando && <Cargando />}
            {datos && !tablero && (
                <form className="qz-form" onSubmit={crear}>
                    <fieldset className="qz-modos">
                        <legend className="lm-label">{t('tablero.modo')}</legend>
                        {['race', 'coop'].map((m) => (
                            <label key={m} className="qz-modo">
                                <input type="radio" name="tab-modo" value={m} checked={f.mode === m} onChange={cambiar('mode')} />
                                <span><strong>{t(`tablero.modo.${m}`)}</strong> {t(`tablero.modoAyuda.${m}`)}</span>
                            </label>
                        ))}
                    </fieldset>
                    <div className="qz-campos">
                        <div>
                            <label className="lm-label" htmlFor="tab-avance">{t('tablero.avance')}</label>
                            <select id="tab-avance" className="lm-select" value={f.advance} onChange={cambiar('advance')}>
                                {[1, 2, 3].map((n) => <option key={n} value={n}>{n === 1 ? t('tablero.unaCasilla') : t('tablero.casillasN', { n })}</option>)}
                            </select>
                        </div>
                        <div>
                            <label className="lm-label" htmlFor="tab-largo">{t('tablero.largo')}</label>
                            <input id="tab-largo" className="lm-input" type="number" min={10} max={60} required value={f.length} onChange={cambiar('length')} />
                        </div>
                    </div>
                    <div className="qz-campos">
                        <div>
                            <label className="lm-label" htmlFor="tab-sesion">{t('tablero.turnosPorSesion')}</label>
                            <input id="tab-sesion" className="lm-input" type="number" min={1} max={20} required value={f.turns_per_session} onChange={cambiar('turns_per_session')} aria-describedby="tab-sesion-ayuda" />
                            <p id="tab-sesion-ayuda" className="qz-ayuda">{t('tablero.turnosPorSesionAyuda')}</p>
                        </div>
                        {f.mode === 'coop' && (
                            <div>
                                <label className="lm-label" htmlFor="tab-limite">{t('tablero.limite')}</label>
                                <input id="tab-limite" className="lm-input" type="number" min={1} max={100} required value={f.turn_limit} onChange={cambiar('turn_limit')} />
                            </div>
                        )}
                    </div>
                    {!partida.ready && <p className="qz-ayuda">{t('tablero.aunNoLista')}</p>}
                    <div className="qz-acciones">
                        <button type="submit" className="lm-btn" disabled={ocupado}>{t('tablero.crear')}</button>
                    </div>
                </form>
            )}
            {tablero && (
                <>
                    <div className="lm-metas">
                        <span>{t(`tablero.modo.${tablero.mode}`)}</span>
                        <span>{t('tablero.sesionN', { n: tablero.session })}</span>
                        <span>{t('tablero.metaAvance', { n: tablero.advance })}</span>
                        <span>{t('tablero.metaTurnos', { n: tablero.turns_per_session })}</span>
                        {tablero.mode === 'coop' && <span>{t('tablero.metaLimite', { n: tablero.turn_limit })}</span>}
                        <span>{t('tablero.metaDuelos', { n: tablero.teacher.duels_open })}</span>
                        <span>{t('tablero.metaRebotes', { n: tablero.teacher.rebounds_waiting })}</span>
                    </div>
                    <Resultado tablero={tablero} />
                    <div className="qz-acciones" style={{ margin: '1rem 0 1.4rem' }}>
                        <button type="button" className="lm-btn" disabled={ocupado || tablero.finished} onClick={() => hacer(() => api.post(`${url}/session`))}>
                            {t('tablero.nuevaSesion')}
                        </button>
                        <BotonConfirmar pregunta={t('tablero.borrarPregunta')} onConfirmar={() => hacer(() => api.delete(url))}>{t('tablero.borrar')}</BotonConfirmar>
                    </div>
                    <p className="qz-ayuda">{t('tablero.nuevaSesionAyuda')}</p>
                    <h3 className="lm-sub">{t('tablero.explicacionesTitulo')}</h3>
                    {tablero.teacher.explains_pending.length === 0
                        ? <p className="qz-vacio">{t('tablero.explicacionesNinguna')}</p>
                        : (
                            <ul className="qz-explicaciones">
                                {tablero.teacher.explains_pending.map((e) => (
                                    <li key={e.id} className="qz-explicacion">
                                        <p className="qz-dato">{t('tablero.explicacionDe', { equipo: e.team_name })}</p>
                                        <p><strong>{e.question}</strong> · {t('tablero.correctaEs', { opcion: e.correct })}</p>
                                        <blockquote className="qz-cita">{e.text}</blockquote>
                                        <div className="qz-acciones">
                                            <button type="button" className="lm-btn" disabled={ocupado} onClick={() => hacer(() => api.post(`${url}/explains/${e.id}`, { accept: true }))}>
                                                {t('tablero.darPorBuena')}
                                            </button>
                                            <button type="button" className="lm-btn-ghost" disabled={ocupado} onClick={() => hacer(() => api.post(`${url}/explains/${e.id}`, { accept: false }))}>
                                                {t('tablero.noDarPorBuena')}
                                            </button>
                                        </div>
                                    </li>
                                ))}
                            </ul>
                        )}
                    <h3 className="lm-sub">{t('tablero.fichasTitulo')}</h3>
                    <Fichas tablero={tablero} conTurnos />
                    <h3 className="lm-sub">{t('tablero.elCamino')}</h3>
                    <Camino tablero={tablero} />
                </>
            )}
        </>
    );
}
