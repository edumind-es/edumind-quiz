import React from 'react';
import { t } from '../i18n';

// Iniciales para la ficha de un equipo: «Los Rayos» → «LR»
function iniciales(nombre) {
    const palabras = nombre.trim().split(/\s+/).filter(Boolean);
    const letras = palabras.length > 1 ? palabras.slice(0, 2).map((p) => p[0]) : [...(palabras[0] ?? '?').slice(0, 2)];
    return letras.join('').toUpperCase();
}

// Mundo de cada casilla especial (docs/DISENO_JUEGO.md, 5.4)
const MUNDO_ESPECIAL = { duel: 'fisico', rebound: 'mental', help: 'social', explain: 'emocional', pause: 'interior' };

// Letras de la palabra más larga de un nombre. La hoja de estilos la usa para encoger
// la letra de la casilla lo justo para que esa palabra quepa entera en una línea.
function letrasPalabraMasLarga(nombre) {
    return Math.max(1, ...String(nombre).split(/[\s-]+/).map((p) => [...p].length));
}

// El camino del tablero: salida, casillas y meta, con las fichas encima.
// Se lee en orden (es una lista numerada) y cada casilla dice qué es y quién está.
export default function Camino({ tablero, propio = null }) {
    const porCasilla = {};
    for (const f of tablero.pieces) (porCasilla[f.position] ??= []).push(f);
    return (
        <ol className="qz-camino" aria-label={t('tablero.camino', { n: tablero.length })}>
            {tablero.cells.map((c, i) => {
                const fichas = porCasilla[i] ?? [];
                const nombre = c.type === 'area' ? c.area ?? t('tablero.area') : t(`tablero.casilla.${c.type}`);
                return (
                    <li key={i} className="qz-casilla" data-tipo={c.type}
                        data-mundo={c.type === 'area' ? (c.area_id ?? 0) % 5 : undefined}
                        data-especial={MUNDO_ESPECIAL[c.type]}>
                        <span className="qz-casilla__num" aria-hidden="true">{c.type === 'start' ? '' : c.type === 'goal' ? '★' : i}</span>
                        <span className="qz-casilla__nombre" style={{ '--letras': letrasPalabraMasLarga(nombre) }}>{nombre}</span>
                        {fichas.length > 0 && (
                            <span className="qz-casilla__fichas">
                                {fichas.map((f) => (
                                    <span key={f.team_id} className="qz-ficha" data-propia={f.team_id === propio ? 'true' : undefined} title={f.team_name} aria-hidden="true">
                                        {iniciales(f.team_name)}
                                    </span>
                                ))}
                            </span>
                        )}
                        <span className="qz-solo-lector">
                            {c.type !== 'start' && c.type !== 'goal' ? t('tablero.casillaN', { n: i }) + '. ' : ''}
                            {fichas.length > 0 ? t('tablero.aqui', { equipos: fichas.map((f) => f.team_name).join(', ') }) : ''}
                        </span>
                    </li>
                );
            })}
        </ol>
    );
}

// Situación de cada equipo, de quien va más adelante a quien va más atrás
export function Fichas({ tablero, propio = null, conTurnos = false }) {
    const orden = [...tablero.pieces].sort((a, b) => b.position - a.position || a.team_name.localeCompare(b.team_name));
    return (
        <table className="lm-table qz-fichas">
            <thead>
                <tr>
                    <th scope="col">{t('equipos.equipo')}</th>
                    <th scope="col">{t('tablero.casillaCol')}</th>
                    {conTurnos && <th scope="col">{t('tablero.turnosCol')}</th>}
                    <th scope="col">{t('tablero.fichasAyudaCol')}</th>
                </tr>
            </thead>
            <tbody>
                {orden.map((f) => (
                    <tr key={f.team_id} className={f.team_id === propio ? 'qz-propio' : undefined}>
                        <th scope="row"><span className="qz-ficha" aria-hidden="true">{iniciales(f.team_name)}</span> {f.team_name}</th>
                        <td>{f.arrived ? t('tablero.enMeta') : t('tablero.deN', { n: f.position, total: tablero.length })}</td>
                        {conTurnos && <td>{f.turns_left}</td>}
                        <td>{f.help_tokens}</td>
                    </tr>
                ))}
            </tbody>
        </table>
    );
}

// Cómo va la partida: quién ganó o cómo acabó el cooperativo
export function Resultado({ tablero }) {
    if (!tablero.finished) return null;
    const texto = tablero.mode === 'race' ? t('tablero.ganador', { equipo: tablero.winner ?? '' })
        : tablero.result === 'won' ? t('tablero.coopGanado') : t('tablero.coopPerdido');
    return <p className="qz-resultado-tablero" role="status">{texto}</p>;
}
