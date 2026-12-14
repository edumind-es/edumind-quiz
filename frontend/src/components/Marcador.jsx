import React from 'react';
import { t } from '../i18n';

// Tabla del marcador: la usan la vista para proyectar del docente y la pantalla del equipo.
export default function Marcador({ equipos, propioId = null }) {
    if (equipos.length === 0) return <p className="qz-vacio">{t('marcador.sinEquipos')}</p>;
    const resultado = (r) => (r ? `${r.score} / ${r.total}` : '—');
    return (
        <table className="lm-table">
            <caption className="qz-solo-lector">{t('marcador.titulo')}</caption>
            <thead>
                <tr>
                    <th scope="col">{t('marcador.puesto')}</th>
                    <th scope="col">{t('marcador.equipo')}</th>
                    <th scope="col">{t('marcador.mejor')}</th>
                    <th scope="col">{t('marcador.ultima')}</th>
                    <th scope="col">{t('marcador.rondas')}</th>
                    <th scope="col">{t('brujula.nombre')}</th>
                </tr>
            </thead>
            <tbody>
                {equipos.map((e, i) => (
                    <tr key={e.team_id} className={e.team_id === propioId ? 'qz-propio' : undefined}>
                        <td className="qz-marcador__puesto">{e.best ? i + 1 : '—'}</td>
                        <td className="qz-marcador__equipo">
                            {e.team_name}
                            {e.team_id === propioId && <span className="qz-dato"> · {t('marcador.vosotros')}</span>}
                            {e.playing && <span className="qz-dato"> · {t('marcador.jugando')}</span>}
                        </td>
                        <td>{resultado(e.best)}</td>
                        <td>{resultado(e.last)}</td>
                        <td>{e.rounds}</td>
                        <td>{e.compass?.total ?? 0}</td>
                    </tr>
                ))}
            </tbody>
        </table>
    );
}
