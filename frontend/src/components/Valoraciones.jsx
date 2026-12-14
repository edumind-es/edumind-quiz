import React from 'react';
import { t } from '../i18n';

const VALORACIONES = ['clear', 'confusing', 'easy'];

// Cómo les va a las preguntas en el juego: veces que han salido, aciertos y valoraciones.
// La ven el equipo autor (sus preguntas) y el docente (todas, con su autoría).
export default function Valoraciones({ filas, conAutor = false }) {
    return (
        <ul className="qz-filas">
            {filas.map((f) => (
                <li key={f.question_id} className="qz-fila">
                    <span>
                        <span className="qz-fila__titulo">{f.text}</span>
                        <span className="qz-ayuda" style={{ display: 'block' }}>
                            {f.area}{conAutor && ` · ${f.author ?? t('valorar.delDocente')}`}
                        </span>
                    </span>
                    <span className="qz-datos">
                        {f.played === 0 ? <span className="qz-dato">{t('valorar.sinJugar')}</span> : (
                            <>
                                <span className="qz-dato">{t('valorar.jugada', { n: f.played })}</span>
                                <span className="qz-dato">{t('valorar.aciertos', { n: f.correct })}</span>
                                {VALORACIONES.map((v) => (
                                    <span key={v} className={v === 'confusing' && f.ratings[v] > 0 ? 'qz-dato qz-marca--falta' : 'qz-dato'}>
                                        {t(`valorar.${v}`)}: <b>{f.ratings[v]}</b>
                                    </span>
                                ))}
                            </>
                        )}
                    </span>
                </li>
            ))}
        </ul>
    );
}
