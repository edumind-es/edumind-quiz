import React from 'react';
import { Link } from 'react-router-dom';
import useCarga from '../../hooks/useCarga';
import { t } from '../../i18n';
import { Aviso, Cargando } from '../../components/ui';
import Marcador from '../../components/Marcador';

// El marcador de la partida, visto por un equipo.
export default function TeamScoreboard() {
    const { datos, error, cargando } = useCarga('/game/scoreboard', { cadaMs: 15000 });
    return (
        <div className="lm-page lm-alumno qz-pagina">
            <div className="lm-wrap">
                <header className="qz-cabecera">
                    <p className="lm-kicker">{datos?.game.name ?? ''}</p>
                    <h1 className="lm-display">{t('marcador.titulo')}</h1>
                </header>
                <Aviso>{error}</Aviso>
                {cargando && <Cargando />}
                {datos && <div style={{ overflowX: 'auto' }}><Marcador equipos={datos.teams} propioId={datos.own_team_id} /></div>}
                <div className="qz-acciones" style={{ marginTop: '1.4rem' }}>
                    <Link className="lm-btn-ghost" to="/team">{t('ronda.volver')}</Link>
                </div>
            </div>
        </div>
    );
}
