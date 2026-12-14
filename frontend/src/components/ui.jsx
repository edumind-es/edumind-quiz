import React, { useState } from 'react';
import { t } from '../i18n';

// Nota al margen: errores (role="alert") y avisos (role="status")
export function Aviso({ tipo = 'error', children }) {
    if (!children) return null;
    return (
        <div className={`lm-auto qz-aviso qz-aviso--${tipo}`} role={tipo === 'error' ? 'alert' : 'status'}>
            <span className="lm-flag">{t(tipo === 'error' ? 'comun.error' : 'comun.aviso')}</span>{children}
        </div>
    );
}

// Botón de dos pasos para acciones que no se pueden deshacer: al pulsarlo pide confirmación
export function BotonConfirmar({ children, pregunta, onConfirmar, className = 'lm-btn-ghost qz-peligro' }) {
    const [preguntando, setPreguntando] = useState(false);
    if (!preguntando) {
        return <button type="button" className={className} onClick={() => setPreguntando(true)}>{children}</button>;
    }
    return (
        <span className="qz-confirmar" role="group" aria-label={pregunta}>
            <span className="qz-confirmar__texto">{pregunta}</span>
            <button type="button" className="lm-btn qz-btn-peligro" onClick={() => { setPreguntando(false); onConfirmar(); }}>{t('comun.siBorrar')}</button>
            <button type="button" className="lm-btn-ghost" autoFocus onClick={() => setPreguntando(false)}>{t('comun.cancelar')}</button>
        </span>
    );
}

// Nombre que se puede cambiar en el sitio: muestra el texto y, al pulsar «Cambiar nombre», un campo
export function NombreEditable({ valor, etiqueta, onGuardar, maximo = 60 }) {
    const [editando, setEditando] = useState(false);
    const [texto, setTexto] = useState(valor);
    if (!editando) {
        return (
            <button type="button" className="lm-btn-ghost qz-mini" onClick={() => { setTexto(valor); setEditando(true); }}>
                {t('comun.cambiarNombre')}
            </button>
        );
    }
    const enviar = async (e) => {
        e.preventDefault();
        if (texto.trim() && texto.trim() !== valor) await onGuardar(texto.trim());
        setEditando(false);
    };
    return (
        <form className="qz-enlinea" onSubmit={enviar}>
            <input className="lm-input" aria-label={etiqueta} value={texto} maxLength={maximo} autoFocus required onChange={(e) => setTexto(e.target.value)} />
            <button type="submit" className="lm-btn qz-mini">{t('comun.guardar')}</button>
            <button type="button" className="lm-btn-ghost qz-mini" onClick={() => setEditando(false)}>{t('comun.cancelar')}</button>
        </form>
    );
}

export function Cargando() {
    return <p className="qz-cargando" role="status">{t('comun.cargando')}</p>;
}
