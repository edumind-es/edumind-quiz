import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../../api';
import descargar from '../../descargar';
import useCarga from '../../hooks/useCarga';
import useInstancia from '../../hooks/useInstancia';
import { useAuth } from '../../context/AuthContext';
import { diaDelAnio } from '../../fechas';
import { t, mensajeDeError } from '../../i18n';
import { Aviso, Cargando } from '../../components/ui';

// La cuenta del docente: qué se guarda, llevárselo, cambiar la contraseña y borrarlo todo.
export default function Cuenta() {
    const { datos: cuenta, error: errorCarga, cargando } = useCarga('/teacher/account');
    const instancia = useInstancia();
    const { logout } = useAuth();
    const [error, setError] = useState('');
    const [aviso, setAviso] = useState('');
    const [clave, setClave] = useState({ actual: '', nueva: '', repetida: '' });
    const [claveBorrado, setClaveBorrado] = useState('');
    const [confirmando, setConfirmando] = useState(false);

    const limpiar = () => { setError(''); setAviso(''); };

    const exportar = async () => {
        limpiar();
        try {
            setAviso(t('datos.descargado', { nombre: await descargar('/teacher/account/export') }));
        } catch (err) {
            setError(mensajeDeError(err, 'datos.noDescargado'));
        }
    };

    const cambiarClave = async (e) => {
        e.preventDefault();
        limpiar();
        if (clave.nueva !== clave.repetida) return setError(t('cuenta.noCoinciden'));
        try {
            await api.put('/teacher/account/password', { current_password: clave.actual, new_password: clave.nueva });
            setClave({ actual: '', nueva: '', repetida: '' });
            setAviso(t('cuenta.claveCambiada'));
        } catch (err) {
            setError(mensajeDeError(err));
        }
        return undefined;
    };

    const borrarCuenta = async (e) => {
        e.preventDefault();
        limpiar();
        try {
            await api.post('/teacher/account/delete', { password: claveBorrado });
            // Se cierra la sesión y se carga la portada desde cero: así no queda en
            // memoria ningún dato de la cuenta borrada
            logout();
            window.location.assign('/');
        } catch (err) {
            setError(mensajeDeError(err));
        }
    };

    return (
        <div className="lm-page qz-pagina">
            <div className="lm-wrap">
                <div className="lm-plate-meta">
                    <span className="lm-fig">EDUmind · Quiz</span>
                    <span>{t('cuenta.fig')}</span>
                </div>
                <header className="qz-cabecera">
                    <p className="qz-miga"><Link to="/teacher/dashboard">← {t('docente.volver')}</Link></p>
                    <h1 className="lm-display">{t('cuenta.titulo')}</h1>
                </header>

                <Aviso>{error || errorCarga}</Aviso>
                <Aviso tipo="aviso">{aviso}</Aviso>
                {cargando && <Cargando />}

                {cuenta && (
                    <>
                        <section className="lm-section qz-seccion" aria-labelledby="cu-datos">
                            <span className="lm-num" aria-hidden="true">01</span>
                            <div className="lm-sec-body">
                                <h2 id="cu-datos">{t('cuenta.queSeGuarda')}</h2>
                                <dl className="lm-facts" style={{ margin: 0 }}>
                                    <div className="lm-f"><dt className="lm-k">{t('cuenta.usuario')}</dt><dd className="lm-v" style={{ margin: 0 }}>{cuenta.username}</dd></div>
                                    <div className="lm-f"><dt className="lm-k">{t('cuenta.correo')}</dt><dd className="lm-v" style={{ margin: 0 }}>{cuenta.email || t('cuenta.sinCorreo')}</dd></div>
                                    <div className="lm-f"><dt className="lm-k">{t('cuenta.aulas')}</dt><dd className="lm-v" style={{ margin: 0 }}>{cuenta.classrooms}</dd></div>
                                    {instancia?.controller && <div className="lm-f"><dt className="lm-k">{t('cuenta.responsable')}</dt><dd className="lm-v" style={{ margin: 0 }}>{instancia.controller}</dd></div>}
                                </dl>
                                <p className="qz-texto" style={{ marginTop: '1rem' }}>
                                    {t('cuenta.queSeGuardaTexto')}{' '}
                                    {instancia?.purge_day ? t('cuenta.purga', { dia: diaDelAnio(instancia.purge_day) }) : t('cuenta.sinPurga')}
                                </p>
                                <button type="button" className="lm-btn" onClick={exportar}>{t('cuenta.exportar')}</button>
                            </div>
                        </section>

                        <section className="lm-section qz-seccion" aria-labelledby="cu-clave">
                            <span className="lm-num" aria-hidden="true">02</span>
                            <div className="lm-sec-body">
                                <h2 id="cu-clave">{t('cuenta.cambiarClave')}</h2>
                                <form className="qz-form" onSubmit={cambiarClave} style={{ maxWidth: '420px' }}>
                                    <div>
                                        <label className="lm-label" htmlFor="cu-actual">{t('cuenta.claveActual')}</label>
                                        <input id="cu-actual" className="lm-input" type="password" autoComplete="current-password" required value={clave.actual} onChange={(e) => setClave({ ...clave, actual: e.target.value })} />
                                    </div>
                                    <div>
                                        <label className="lm-label" htmlFor="cu-nueva">{t('cuenta.claveNueva')}</label>
                                        <input id="cu-nueva" className="lm-input" type="password" autoComplete="new-password" minLength={8} required aria-describedby="cu-nueva-ayuda" value={clave.nueva} onChange={(e) => setClave({ ...clave, nueva: e.target.value })} />
                                        <p className="qz-ayuda" id="cu-nueva-ayuda">{t('cuenta.claveAyuda')}</p>
                                    </div>
                                    <div>
                                        <label className="lm-label" htmlFor="cu-repetida">{t('cuenta.claveRepetida')}</label>
                                        <input id="cu-repetida" className="lm-input" type="password" autoComplete="new-password" minLength={8} required value={clave.repetida} onChange={(e) => setClave({ ...clave, repetida: e.target.value })} />
                                    </div>
                                    <div><button type="submit" className="lm-btn">{t('cuenta.guardarClave')}</button></div>
                                </form>
                            </div>
                        </section>

                        <section className="lm-section qz-seccion" aria-labelledby="cu-borrar">
                            <span className="lm-num" aria-hidden="true">03</span>
                            <div className="lm-sec-body">
                                <h2 id="cu-borrar">{t('cuenta.borrarTitulo')}</h2>
                                <p className="qz-texto">{t('cuenta.borrarTexto')}</p>
                                {!confirmando ? (
                                    <button type="button" className="lm-btn-ghost qz-peligro" onClick={() => setConfirmando(true)}>{t('cuenta.borrar')}</button>
                                ) : (
                                    <form className="qz-form" onSubmit={borrarCuenta} style={{ maxWidth: '420px' }}>
                                        <div>
                                            <label className="lm-label" htmlFor="cu-borrar-clave">{t('cuenta.borrarClave')}</label>
                                            <input id="cu-borrar-clave" className="lm-input" type="password" autoComplete="current-password" required autoFocus value={claveBorrado} onChange={(e) => setClaveBorrado(e.target.value)} />
                                        </div>
                                        <div className="qz-acciones">
                                            <button type="submit" className="lm-btn qz-btn-peligro">{t('cuenta.borrarDefinitivo')}</button>
                                            <button type="button" className="lm-btn-ghost" onClick={() => { setConfirmando(false); setClaveBorrado(''); }}>{t('comun.cancelar')}</button>
                                        </div>
                                    </form>
                                )}
                            </div>
                        </section>
                    </>
                )}
            </div>
        </div>
    );
}
