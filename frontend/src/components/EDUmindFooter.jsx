/*
 * Copyright (C) 2024-2026 Luis Vilela Acuña <contacto@edumind.es>
 * Author: Luis Vilela Acuña
 * Licencia: AGPL-3.0-or-later OR EUPL-1.2
 */

import useInstancia from '../hooks/useInstancia';
import { t } from '../i18n';

// Del proyecto (igual en todas las instalaciones): cómo se ha hecho el software
const ENLACE_IA = 'https://edumind.es/es/legal/ia';
const enlace = { color: 'inherit', textDecoration: 'underline' };

export default function EDUmindFooter({ appName = 'EDUmind Quiz', version = '1.0.0' }) {
  const year = new Date().getFullYear();
  const instancia = useInstancia();
  return (
    <footer style={{
      marginTop: '2rem',
      padding: '1.5rem 1rem',
      borderTop: '2px solid var(--lm-rule-strong)',
      textAlign: 'center',
      fontSize: '0.8rem',
      color: 'var(--lm-ink-2)',
      background: 'var(--lm-paper)',
    }}>
      <p style={{ margin: '0 0 0.5rem' }}>
        <strong style={{ color: 'var(--lm-ink)' }}>{appName}</strong>
        {' '}v{version}{' · '}
        © {year} EDUmind® — Luis Vilela Acuña
      </p>
      <p style={{ margin: '0 0 0.5rem' }}>
        {t('pie.licencia')}{' '}
        <a href="https://www.gnu.org/licenses/agpl-3.0.html" target="_blank" rel="noopener noreferrer" style={{ color: 'inherit', textDecoration: 'underline' }}>AGPL-3.0-or-later</a>
        {' / '}
        <a href="https://eupl.eu/1.2/es/" target="_blank" rel="noopener noreferrer" style={{ color: 'inherit', textDecoration: 'underline' }}>EUPL-1.2</a>
        {' · '}
        <a href="https://github.com/edumind-es/edumind-quiz" target="_blank" rel="noopener noreferrer" style={{ color: 'inherit', textDecoration: 'underline' }}>
          {t('pie.codigo')}
        </a>
        {' · '}
        <a href="https://github.com/edumind-es/edumind-quiz/blob/main/CREDITS.md" target="_blank" rel="noopener noreferrer" style={{ color: 'inherit', textDecoration: 'underline' }}>
          {t('pie.creditos')}
        </a>
        {' · '}
        <a href="https://github.com/edumind-es/edumind-quiz/blob/main/PRIVACY.md" target="_blank" rel="noopener noreferrer" style={{ color: 'inherit', textDecoration: 'underline' }}>
          {t('pie.datos')}
        </a>
      </p>
      <p style={{ margin: '0 0 0.5rem' }}>
        {t('pie.hechoConIa')}{' '}
        <a href="https://github.com/edumind-es/edumind-quiz#hecho-con-ia" target="_blank" rel="noopener noreferrer" style={{ color: 'inherit', textDecoration: 'underline' }}>{t('pie.comprobado')}</a>.
      </p>
      {/* De esta instalación: quien la despliega responde de los datos y pone sus textos legales (backend/.env) */}
      <p style={{ margin: 0 }}>
        {instancia?.controller
          ? <>{t('pie.responsable')} <strong style={{ color: 'var(--lm-ink)' }}>{instancia.controller}</strong></>
          : t('pie.sinResponsable')}
        {instancia?.contact && <>{' · '}<a href={`mailto:${instancia.contact}`} style={enlace}>{instancia.contact}</a></>}
        {instancia?.privacy_url && <>{' · '}<a href={instancia.privacy_url} target="_blank" rel="noopener noreferrer" style={enlace}>{t('pie.privacidad')}</a></>}
        {instancia?.legal_url && <>{' · '}<a href={instancia.legal_url} target="_blank" rel="noopener noreferrer" style={enlace}>{t('pie.avisoLegal')}</a></>}
        {' · '}<a href={ENLACE_IA} target="_blank" rel="noopener noreferrer" style={enlace}>{t('pie.ia')}</a>
      </p>
    </footer>
  );
}
