// Pasa el analizador axe-core (WCAG 2.0, 2.1 y 2.2, niveles A y AA) por todas las
// pantallas de la app, con datos de ejemplo creados por la API.
// Necesita Playwright y axe-core instalados aparte, y la app arrancada con el
// registro de docentes abierto:
//   PW=…/node_modules/playwright AXE=…/node_modules/axe-core/axe.min.js BASE=http://127.0.0.1:8099 node e2e/accesibilidad.cjs
const fs = require('fs');
const { chromium } = require(process.env.PW);
const BASE = process.env.BASE;
const axe = fs.readFileSync(process.env.AXE, 'utf8');
const ETIQUETAS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

const api = async (ruta, { metodo = 'GET', cuerpo, token, formulario } = {}) => {
  const res = await fetch(`${BASE}/api${ruta}`, {
    method: metodo,
    headers: { ...(cuerpo ? { 'Content-Type': 'application/json' } : {}), ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    body: formulario ? new URLSearchParams(formulario) : (cuerpo ? JSON.stringify(cuerpo) : undefined),
  });
  if (!res.ok) throw new Error(`${metodo} ${ruta}: ${res.status} ${await res.text()}`);
  return res.status === 204 ? null : res.json();
};

(async () => {
  // --- Datos de ejemplo
  const usuario = `axe${Date.now()}`;
  await api('/auth/register', { metodo: 'POST', cuerpo: { username: usuario, password: 'secreta123' } });
  const docente = (await api('/auth/token', { metodo: 'POST', formulario: { username: usuario, password: 'secreta123' } })).access_token;
  const aula = await api('/teacher/classrooms', { metodo: 'POST', token: docente, cuerpo: { name: '6.º A' } });
  const partida = await api('/teacher/proposals', { metodo: 'POST', token: docente, cuerpo: { name: 'Repaso', classroom_id: aula.id, min_questions: 1, num_options: 3, questions_per_round: 2 } });
  const area = await api('/teacher/areas', { metodo: 'POST', token: docente, cuerpo: { name: 'El cuerpo humano', proposal_id: partida.id } });
  const equipos = [];
  for (const name of ['Los Rayos', 'Los Truenos']) {
    const e = await api('/teacher/teams', { metodo: 'POST', token: docente, cuerpo: { name, proposal_id: partida.id } });
    equipos.push({ ...e, sesion: await api('/auth/team/login', { metodo: 'POST', cuerpo: { pin: e.pin } }) });
  }
  const proponer = (texto, opciones) => api('/student/proposals', { metodo: 'POST', token: equipos[0].sesion.access_token, cuerpo: { area_id: area.id, question_text: texto, options: opciones, correct_option_index: 0, explanation: 'Porque sí.', hint: 'Una pista del equipo.' } });
  const p1 = await proponer('¿Cuántos huesos tiene un adulto?', ['206', '106', '306']);
  const p2 = await proponer('¿Qué órgano bombea la sangre?', ['El corazón', 'El hígado', 'El pulmón']);
  const p3 = await proponer('¿Cuántos pulmones tenemos?', ['Dos', 'Uno', 'Tres']);
  await proponer('¿Pendiente de revisar?', ['Sí', 'No', 'Quizá']);
  for (const p of [p1, p2]) await api(`/teacher/questions/${p.id}/review`, { metodo: 'PUT', token: docente, cuerpo: { status: 'validated' } });
  await api(`/teacher/questions/${p3.id}/review`, { metodo: 'PUT', token: docente, cuerpo: { status: 'returned', teacher_feedback: 'Revisad la ortografía.' } });

  const nav = await chromium.launch();
  const total = [];
  const revisar = async (pagina, nombre) => {
    await pagina.waitForTimeout(250);
    await pagina.evaluate(axe);
    const r = await pagina.evaluate((etiquetas) => window.axe.run(document, { runOnly: { type: 'tag', values: etiquetas } }), ETIQUETAS);
    for (const v of r.violations) total.push({ pantalla: nombre, regla: v.id, impacto: v.impact, ayuda: v.help, nodos: v.nodes.slice(0, 3).map((n) => n.target.join(' ') + ' → ' + (n.failureSummary || '').split('\n').slice(1, 2).join(' ').trim().slice(0, 140)) });
    console.log(`${r.violations.length ? 'NO' : 'OK'}  ${nombre}  (${r.passes.length} reglas pasadas, ${r.violations.length} fallos)`);
  };
  const contexto = async (sesion, ancho = 1280) => {
    const ctx = await nav.newContext({ viewport: { width: ancho, height: 900 }, bypassCSP: true, locale: 'es-ES' });
    await ctx.addInitScript((s) => { for (const [k, v] of Object.entries(s)) localStorage.setItem(k, v); }, sesion);
    return ctx.newPage();
  };

  // --- Sin sesión
  let p = await contexto({});
  for (const [ruta, nombre, espera] of [['/', 'Portada', 'h1'], ['/teacher/login', 'Acceso docente', 'h1'], ['/teacher/register', 'Registro docente', 'h1'], ['/setup', 'Primera instalación', 'h1'], ['/team/login', 'Entrada de equipos', 'h1'], ['/express', 'Express · preparar', 'h1']]) {
    await p.goto(BASE + ruta); await p.waitForSelector(espera); await revisar(p, nombre);
  }
  // Express: escribir una pregunta, jugar y resultado
  await p.getByText('Escribir una pregunta').click();
  await p.locator('#ex-texto').fill('¿Cuántas comidas se recomiendan al día?');
  await p.getByLabel('Respuesta A').fill('Cinco'); await p.getByLabel('Respuesta B').fill('Una');
  await revisar(p, 'Express · escribir pregunta');
  await p.getByRole('button', { name: 'Añadir la pregunta' }).click();
  await p.getByRole('button', { name: 'Empezar la partida' }).click();
  await p.waitForSelector('.qz-express__opciones'); await revisar(p, 'Express · pregunta (tema nocturno)');
  await p.getByRole('button', { name: 'Mostrar la respuesta' }).click();
  await p.getByRole('button', { name: /Equipo 1/ }).click(); await revisar(p, 'Express · respuesta y aciertos');
  await p.getByRole('button', { name: 'Ver el resultado' }).click(); await p.waitForSelector('table'); await revisar(p, 'Express · resultado');

  // --- Docente
  p = await contexto({ token: docente, role: 'teacher', name: usuario });
  await p.goto(BASE + '/teacher/dashboard'); await p.getByRole('link', { name: 'Repaso' }).waitFor(); await revisar(p, 'Docente · aulas y partidas');
  await p.getByText('Nueva partida en esta aula').click(); await revisar(p, 'Docente · nueva partida (formulario)');
  await p.getByRole('button', { name: 'Borrar aula' }).click(); await revisar(p, 'Docente · confirmación de borrado');
  await p.goto(BASE + `/teacher/game/${partida.id}`); await p.locator('article.qz-pregunta').first().waitFor(); await revisar(p, 'Docente · partida (revisión pendiente)');
  await p.getByRole('button', { name: 'Devolver con comentario' }).first().click(); await revisar(p, 'Docente · devolver con comentario');
  await p.getByRole('button', { name: /Devueltas/ }).click(); await p.getByText('Revisad la ortografía.').waitFor(); await revisar(p, 'Docente · preguntas devueltas');
  await p.goto(BASE + `/teacher/game/${partida.id}/scoreboard`); await p.waitForSelector('table'); await revisar(p, 'Docente · marcador (tema nocturno)');
  await p.goto(BASE + '/teacher/account'); await p.getByRole('heading', { name: 'Cambiar la contraseña' }).waitFor(); await revisar(p, 'Docente · mi cuenta');

  // --- Equipo (tableta y móvil)
  const s = equipos[1].sesion;
  const sesionEquipo = { team_token: s.access_token, team_name: s.team_name, team_id: String(s.team_id), proposal_id: String(s.proposal_id) };
  const s0 = equipos[0].sesion;
  p = await contexto({ team_token: s0.access_token, team_name: s0.team_name, team_id: String(s0.team_id), proposal_id: String(s0.proposal_id) }, 1024);
  await p.goto(BASE + '/team'); await p.locator('article.qz-pregunta').first().waitFor(); await revisar(p, 'Equipo · sala con propuestas');
  await p.getByRole('button', { name: 'Corregir y volver a enviar' }).click(); await revisar(p, 'Equipo · corregir pregunta');
  // Con tiempo por pregunta, para revisar también el reloj
  await api(`/teacher/proposals/${partida.id}`, { metodo: 'PUT', token: docente, cuerpo: { seconds_per_question: 90 } });
  p = await contexto(sesionEquipo, 390);
  await p.goto(BASE + '/team/game'); await p.waitForSelector('.ea-opcion'); await revisar(p, 'Equipo · pregunta de la ronda (móvil)');
  await p.getByRole('button', { name: '50/50' }).click(); await p.locator('.ea-descartada').waitFor();
  await p.getByRole('button', { name: 'Pista', exact: true }).click(); await p.getByText('Una pista del equipo.').waitFor(); await revisar(p, 'Equipo · comodines usados y reloj (móvil)');
  await p.locator('.ea-opcion:not(.ea-descartada)').first().click(); await p.getByRole('button', { name: /Lo sabemos/ }).click(); await revisar(p, 'Equipo · respuesta y semáforo elegidos (móvil)'); await p.getByRole('button', { name: 'Responder' }).click();
  await p.locator('.ea-correccion').waitFor(); await p.waitForTimeout(300); await revisar(p, 'Equipo · corrección (móvil)');
  await p.getByRole('button', { name: 'Clara', exact: true }).click(); await p.getByText('Guardada.', { exact: false }).waitFor(); await revisar(p, 'Equipo · pregunta valorada (móvil)');
  await p.getByRole('button', { name: 'Siguiente pregunta' }).click(); await p.locator('.ea-correccion').waitFor({ state: 'detached' }); await revisar(p, 'Equipo · comodines ya usados (móvil)'); await p.locator('.ea-opcion').first().click(); await p.getByRole('button', { name: /Lo sabemos/ }).click(); await revisar(p, 'Equipo · respuesta y semáforo elegidos (móvil)'); await p.getByRole('button', { name: 'Responder' }).click();
  await p.getByRole('button', { name: 'Ver el resultado' }).click(); await p.locator('.ea-final__cifras').waitFor(); await revisar(p, 'Equipo · resultado (móvil)');
  await p.goto(BASE + '/team/scoreboard'); await p.waitForSelector('table'); await revisar(p, 'Equipo · marcador (móvil)');
  // Lo que ven el equipo autor y el docente de las valoraciones
  p = await contexto({ team_token: s0.access_token, team_name: s0.team_name, team_id: String(s0.team_id), proposal_id: String(s0.proposal_id) }, 1024);
  await p.goto(BASE + '/team'); await p.getByRole('heading', { name: 'Qué opinan de vuestras preguntas' }).waitFor(); await revisar(p, 'Equipo · valoraciones de sus preguntas');
  p = await contexto({ token: docente, role: 'teacher', name: usuario });
  await p.goto(BASE + `/teacher/game/${partida.id}`); await p.getByText('Clara: 1').waitFor(); await revisar(p, 'Docente · valoraciones de las preguntas');

  // Tablero de los Cinco Mundos: el docente lo crea y un equipo juega un turno
  const captura = async (pagina, nombre) => { if (process.env.CAPTURAS) await pagina.screenshot({ path: `${process.env.CAPTURAS}/${nombre}.png`, fullPage: true }); };
  await p.getByRole('heading', { name: 'Tablero de los Cinco Mundos' }).waitFor(); await revisar(p, 'Docente · crear el tablero');
  await p.getByLabel(/Cooperativo/).check(); await p.getByLabel('Turnos de cada equipo por sesión').fill('2');
  await p.getByRole('button', { name: 'Crear el tablero' }).click(); await p.locator('.qz-camino').waitFor(); await revisar(p, 'Docente · tablero creado'); await captura(p, 'tablero-docente');
  p = await contexto(sesionEquipo, 1024);
  await p.goto(BASE + '/team'); await p.getByRole('link', { name: 'Ir al tablero' }).click(); await p.locator('.qz-camino').waitFor(); await revisar(p, 'Equipo · tablero'); await captura(p, 'tablero-equipo');
  await p.getByRole('button', { name: 'Jugar un turno' }).click(); await p.locator('.ea-opcion').first().waitFor(); await revisar(p, 'Equipo · turno del tablero');
  await p.locator('.ea-opcion').first().click(); await p.getByRole('button', { name: /Lo sabemos/ }).click(); await p.getByRole('button', { name: 'Responder' }).click();
  await p.locator('.ea-correccion').waitFor(); await p.waitForTimeout(300); await revisar(p, 'Equipo · corrección del turno'); await captura(p, 'tablero-turno');
  await p.getByRole('button', { name: 'Ver el tablero' }).click(); await p.locator('.qz-camino').waitFor();
  p = await contexto(sesionEquipo, 390);
  await p.goto(BASE + '/team/board'); await p.locator('.qz-camino').waitFor(); await revisar(p, 'Equipo · tablero (móvil)'); await captura(p, 'tablero-movil');
  p = await contexto({ token: docente, role: 'teacher', name: usuario });
  await p.goto(BASE + `/teacher/game/${partida.id}`); await p.locator('.qz-camino').waitFor();
  await p.getByRole('button', { name: 'Nueva sesión' }).click(); await p.getByText('Sesión 2').waitFor(); await revisar(p, 'Docente · nueva sesión del tablero');

  await nav.close();
  await api('/teacher/account/delete', { metodo: 'POST', token: docente, cuerpo: { password: 'secreta123' } });
  if (total.length) {
    console.log('\nFALLOS:');
    for (const v of total) { console.log(`- [${v.impacto}] ${v.pantalla}: ${v.regla} — ${v.ayuda}`); v.nodos.forEach((n) => console.log('    ' + n)); }
  } else console.log('\nSin fallos de accesibilidad detectables automáticamente.');
  process.exit(total.length ? 1 : 0);
})().catch((e) => { console.error('FALLO:', e.message.split('\n').slice(0, 5).join('\n')); process.exit(2); });
