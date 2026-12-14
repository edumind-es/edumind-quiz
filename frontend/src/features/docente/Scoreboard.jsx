import React from 'react';
import { Link, useParams } from 'react-router-dom';
import useCarga from '../../hooks/useCarga';
import { t } from '../../i18n';
import { Aviso, Cargando } from '../../components/ui';
import Marcador from '../../components/Marcador';

// Marcador para proyectar en el aula: tema nocturno, letra grande, se actualiza solo.
export default function Scoreboard() {
    const { id } = useParams();
    const { datos, error, cargando } = useCarga(`/teacher/proposals/${id}/scoreboard`, { cadaMs: 10000 });
    return (
        <div className="lm-page qz-marcador" data-lm-theme="noche">
            <div className="lm-wrap" style={{ maxWidth: '1280px' }}>
                <div className="lm-plate-meta">
                    <span className="lm-fig">EDUmind · Quiz</span>
                    <span>{t('marcador.fig')}</span>
                </div>
                <header className="qz-cabecera">
                    <p className="qz-miga qz-no-imprimir"><Link to={`/teacher/game/${id}`}>← {t('marcador.volver')}</Link></p>
                    <p className="lm-kicker">{t('marcador.titulo')}</p>
                    <h1 className="lm-display">{datos?.game.name ?? '…'}</h1>
                </header>
                <Aviso>{error}</Aviso>
                {cargando && <Cargando />}
                {datos && <Marcador equipos={datos.teams} />}
                <p className="qz-dato" style={{ marginTop: '1.2rem' }}>{t('marcador.seActualiza')}</p>
            </div>
        </div>
    );
}
