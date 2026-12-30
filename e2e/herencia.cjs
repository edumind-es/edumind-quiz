// Prueba en un navegador real: un equipo nuevo que recibe el número de uno borrado no hereda
// su borrador ni su bandeja de envíos pendientes, y el mismo equipo sí los conserva.
// Necesita la app arrancada con el registro de docentes abierto (crea su propia cuenta).
//   PW=/ruta/a/node_modules/playwright BASE=http://127.0.0.1:5173 node e2e/herencia.cjs
// Sale con 0 si todo es correcto (caso legítimo conservado y nada heredado) y con 1 si no.
const { chromium } = require(process.env.PW);
const BASE = process.env.BASE;
const sufijo = Date.now().toString(36);
let fallos = 0;
const comprobar = (nombre, ok, detalle = '') => { console.log(`${ok ? 'BIEN ' : 'MAL  '} ${nombre}${detalle ? ' — ' + detalle : ''}`); if (!ok) fallos += 1; };

(async () => {
  // --- Docente por la API ---
  const usuario = `maestra_${sufijo}`;
  let r = await fetch(`${BASE}/api/auth/register`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username: usuario, password: 'secreta123' }) });
  if (!r.ok) throw new Error('registro: ' + r.status + ' ' + await r.text());
  r = await fetch(`${BASE}/api/auth/token`, { method: 'POST', body: new URLSearchParams({ username: usuario, password: 'secreta123' }) });
  const { access_token: tokenDocente } = await r.json();
  const docente = async (metodo, ruta, cuerpo) => {
    const res = await fetch(`${BASE}/api/teacher${ruta}`, { method: metodo, headers: { Authorization: `Bearer ${tokenDocente}`, 'Content-Type': 'application/json' }, body: cuerpo ? JSON.stringify(cuerpo) : undefined });
    if (!res.ok) throw new Error(`${metodo} ${ruta}: ${res.status} ${await res.text()}`);
    return res.status === 204 ? null : res.json();
  };
  const aula = await docente('POST', '/classrooms', { name: `Aula ${sufijo}` });
  const partida = await docente('POST', '/proposals', { name: 'Partida', classroom_id: aula.id, min_questions: 1, num_options: 3, questions_per_round: 2 });
  await docente('POST', '/areas', { name: 'Ciencias', proposal_id: partida.id });
  const preguntasDe = async (nombreEquipo) => (await docente('GET', `/proposals/${partida.id}/questions`)).filter((q) => JSON.stringify(q).includes(nombreEquipo)).map((q) => q.question_text);

  const nav = await chromium.launch();
  const ctx = await nav.newContext({ viewport: { width: 1024, height: 900 }, locale: 'es-ES' });
  const p = await ctx.newPage();
  // «Sin red» solo para el envío de preguntas: así la página puede recargarse en desarrollo
  let sinRed = false;
  await p.route('**/api/student/proposals', (ruta) => (sinRed && ruta.request().method() === 'POST' ? ruta.abort() : ruta.continue()));

  const entrar = async (pin, nombre) => {
    await p.goto(BASE + '/team/login');
    await p.getByLabel('PIN del equipo').fill(pin);
    await p.getByRole('button', { name: 'Entrar' }).click();
    await p.getByRole('heading', { name: `Equipo ${nombre}` }).waitFor();
    await p.waitForTimeout(600);   // deja pasar el envío automático de la bandeja al entrar
  };
  const escribir = async (texto) => {
    await p.getByLabel('Pregunta', { exact: true }).fill(texto);
    for (const [i, op] of ['Sí', 'No', 'Quizá'].entries()) await p.getByLabel(`Respuesta ${'ABC'[i]}`).fill(op);
    await p.getByLabel('Explicación', { exact: true }).fill('Lo hemos comprobado en el libro.');
  };
  const estado = async () => ({
    borrador: await p.getByLabel('Pregunta', { exact: true }).inputValue(),
    pendientes: await p.getByRole('heading', { name: /Pendientes de enviar/ }).count() ? (await p.getByRole('heading', { name: /Pendientes de enviar/ }).textContent()) : '',
    claves: await p.evaluate(() => Object.keys(localStorage).filter((c) => /^(borrador|bandeja|marca)/.test(c)).sort().join(' ')),
  });
  // Deja al equipo con una pregunta en la bandeja y otra a medio escribir
  const dejarPendiente = async (marca) => {
    sinRed = true;
    await escribir(`¿Pendiente de ${marca}?`);
    await p.getByRole('button', { name: 'Enviar al docente' }).click();
    await p.getByRole('heading', { name: 'Pendientes de enviar: 1' }).waitFor();
    await p.getByLabel('Pregunta', { exact: true }).fill(`¿Borrador de ${marca}?`);
    await p.waitForTimeout(300);
  };

  // === 1. Caso legítimo: el mismo equipo ===
  const a = await docente('POST', '/teams', { name: 'Los Rayos', proposal_id: partida.id });
  await entrar(a.pin, 'Los Rayos');
  await dejarPendiente('Rayos');
  console.log('  claves en el navegador:', (await estado()).claves);

  await p.reload();
  await p.getByRole('heading', { name: 'Equipo Los Rayos' }).waitFor();
  let e = await estado();
  comprobar('legítimo: tras recargar siguen el borrador y la bandeja', e.borrador === '¿Borrador de Rayos?' && /: 1/.test(e.pendientes), JSON.stringify(e));

  // La sesión caduca (o se cierra la pestaña y se pierde): el equipo vuelve a entrar con su PIN
  await p.evaluate(() => ['team_token', 'team_name', 'team_id', 'proposal_id'].forEach((c) => localStorage.removeItem(c)));
  await entrar(a.pin, 'Los Rayos');
  e = await estado();
  comprobar('legítimo: tras volver a entrar con el PIN siguen el borrador y la bandeja', e.borrador === '¿Borrador de Rayos?' && /: 1/.test(e.pendientes), JSON.stringify(e));

  // Vuelve la red: la pendiente se envía sola
  sinRed = false;
  await p.evaluate(() => window.dispatchEvent(new Event('online')));
  await p.locator('article.qz-pregunta', { hasText: '¿Pendiente de Rayos?' }).waitFor({ timeout: 5000 }).catch(() => {});
  e = await estado();
  const enServidor = await preguntasDe('Los Rayos');
  comprobar('legítimo: al volver la red la pendiente se envía y la bandeja se vacía', e.pendientes === '' && enServidor.includes('¿Pendiente de Rayos?'), `${JSON.stringify(e)} servidor=${JSON.stringify(enServidor)}`);
  comprobar('legítimo: el borrador sigue tras el envío de la bandeja', e.borrador === '¿Borrador de Rayos?');

  // === 2. Equipo nuevo con el número reutilizado (otro nombre) ===
  await p.getByLabel('Pregunta', { exact: true }).fill('');
  await dejarPendiente('Rayos (2)');
  await docente('DELETE', `/teams/${a.id}`);
  const b = await docente('POST', '/teams', { name: 'Los Truenos', proposal_id: partida.id });
  comprobar('preparación: el equipo nuevo recibe el número del borrado', b.id === a.id, `${a.id} → ${b.id}`);
  // En el navegador nadie pulsó «Salir»: la sesión vieja ya no vale (401) y el equipo nuevo entra con su PIN
  await entrar(b.pin, 'Los Truenos');
  e = await estado();
  comprobar('equipo nuevo (otro nombre): no hereda el borrador', e.borrador === '', JSON.stringify(e.borrador));
  comprobar('equipo nuevo (otro nombre): no hereda la bandeja', e.pendientes === '', e.pendientes);
  sinRed = false;
  await p.evaluate(() => window.dispatchEvent(new Event('online')));
  await p.waitForTimeout(1200);
  let deB = await preguntasDe('Los Truenos');
  comprobar('equipo nuevo (otro nombre): no envía como suya la pregunta del equipo anterior', deB.length === 0, JSON.stringify(deB));

  // === 3. Equipo nuevo con el mismo número Y el mismo nombre en la misma partida ===
  await p.getByLabel('Pregunta', { exact: true }).fill('');
  await p.waitForTimeout(300);
  await p.evaluate(() => Object.keys(localStorage).filter((c) => /^bandeja_/.test(c)).forEach((c) => localStorage.removeItem(c)));
  await p.reload();
  await p.getByRole('heading', { name: 'Equipo Los Truenos' }).waitFor();
  await dejarPendiente('Truenos');
  await docente('DELETE', `/teams/${b.id}`);
  const c = await docente('POST', '/teams', { name: 'Los Truenos', proposal_id: partida.id });
  comprobar('preparación: mismo número, mismo nombre, misma partida', c.id === b.id && c.proposal_id === b.proposal_id, `${b.id} → ${c.id}`);
  await entrar(c.pin, 'Los Truenos');
  e = await estado();
  comprobar('equipo nuevo (mismo nombre): no hereda el borrador', e.borrador === '', JSON.stringify(e.borrador));
  comprobar('equipo nuevo (mismo nombre): no hereda la bandeja', e.pendientes === '', e.pendientes);
  sinRed = false;
  await p.evaluate(() => window.dispatchEvent(new Event('online')));
  await p.waitForTimeout(1200);
  deB = await preguntasDe('Los Truenos');
  comprobar('equipo nuevo (mismo nombre): no envía como suya la pregunta del equipo anterior', deB.length === 0, JSON.stringify(deB));

  // === 4. «Salir» sigue sin dejar nada ===
  await dejarPendiente('Truenos nuevos');
  await p.getByRole('button', { name: 'Salir' }).click();
  await p.waitForTimeout(300);
  const restos = await p.evaluate(() => Object.keys(localStorage).filter((k) => /^(borrador|bandeja|marca|team_|proposal_id)/.test(k)).join(' '));
  comprobar('«Salir» no deja nada del equipo en el navegador', restos === '', restos);

  await nav.close();
  console.log(fallos ? `\n${fallos} comprobaciones MAL` : '\nTodo BIEN');
  process.exit(fallos ? 1 : 0);
})().catch((err) => { console.error('ERROR', err); process.exit(2); });
