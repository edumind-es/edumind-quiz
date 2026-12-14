import React from 'react';
import { createPortal } from 'react-dom';
import { tEn } from '../../i18n';

// Una hoja por equipo para repartir en clase: PIN, cómo entrar, áreas de la partida
// y qué se pide. Va fuera de la página (en <body>) para que al imprimir solo salgan
// las hojas; en pantalla no se ve (ver «Hojas de los equipos» en quiz.css).
export default function HojasEquipo({ partida, idioma }) {
    const tx = (clave, valores) => tEn(idioma, clave, valores);
    const sitio = window.location.host;
    return createPortal(
        <div className="qz-hojas-equipo" lang={idioma} aria-hidden="true">
            {partida.teams.map((e) => (
                <article key={e.id} className="qz-hoja">
                    <header className="qz-hoja__cab">
                        <span>EDUmind Quiz · {partida.name}</span>
                        <span>{tx('hoja.titulo')}</span>
                    </header>
                    <h1 className="qz-hoja__equipo">{e.name}</h1>

                    <div className="qz-hoja__pin">
                        <span className="qz-hoja__etiqueta">{tx('hoja.pin')}</span>
                        <span className="qz-hoja__cifras">{e.pin}</span>
                        <span className="qz-hoja__nota">{tx('hoja.guardadlo')}</span>
                    </div>

                    <h2>{tx('hoja.entrarTitulo')}</h2>
                    <ol>
                        <li>{tx('hoja.paso1', { sitio })}</li>
                        <li>{tx('hoja.paso2', { equipos: tx('portada.equipos') })}</li>
                        <li>{tx('hoja.paso3', { entrar: tx('entrada.entrar') })}</li>
                    </ol>

                    <h2>{tx('hoja.areasTitulo')}</h2>
                    {partida.areas.length === 0
                        ? <p>{tx('hoja.sinAreas')}</p>
                        : <ul className="qz-hoja__areas">{partida.areas.map((a) => <li key={a.id}>{a.name}</li>)}</ul>}

                    <h2>{tx('hoja.pideTitulo')}</h2>
                    <ol>
                        <li>{tx('hoja.pide1', { n: partida.num_options })}</li>
                        <li>{tx('hoja.pide2')}</li>
                        <li>{tx('hoja.pide3')}</li>
                        <li>{tx('hoja.pide4', { min: partida.min_questions, q: partida.questions_per_round })}</li>
                        <li>{tx('hoja.pide5')}</li>
                        <li>{tx('hoja.comodines')}</li>
                        {partida.seconds_per_question > 0 && <li>{tx('hoja.tiempo', { n: partida.seconds_per_question })}</li>}
                        <li>{tx('hoja.pide6')}</li>
                    </ol>
                </article>
            ))}
        </div>,
        document.body,
    );
}
