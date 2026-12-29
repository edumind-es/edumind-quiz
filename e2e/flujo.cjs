// Prueba de extremo a extremo en un navegador real: docente y dos equipos.
// Cómo ejecutarla: ver «Prueba de extremo a extremo» en README.md.
const { chromium } = require(process.env.PW);
const BASE = process.env.BASE, API = process.env.API, DIR = process.env.CAPTURAS;
const fs = require('fs');
const fallos = [];
const paso = (m) => console.log('·', m);

(async () => {
  const nav = await chromium.launch();
  globalThis.__nav = nav;
  const nueva = async (ancho = 1280, alto = 900) => {
    const ctx = await nav.newContext({ viewport: { width: ancho, height: alto }, locale: 'es-ES' });   // los textos se buscan en castellano
    const p = await ctx.newPage();
    p.on('console', (m) => { if (m.type() === 'error') fallos.push('consola: ' + m.text()); });
    p.on('pageerror', (e) => fallos.push('excepción: ' + e.message));
    p.on('requestfailed', (r) => fallos.push('petición fallida: ' + r.url()));
    return p;
  };
  const foto = (p, nombre) => p.screenshot({ path: `${DIR}/${nombre}.png`, fullPage: true });

  const doc = await nueva();
  const instancia = await (await fetch(`${API}/api/instance`)).json();
  if (instancia.needs_setup && process.env.CODIGO) {
    // Instalación recién hecha: la primera cuenta se crea desde el navegador con el código del servidor
    await doc.goto(BASE + '/');
    await doc.getByRole('link', { name: 'Hacer la primera instalación' }).click();
    await doc.getByLabel('Código de instalación').fill('AAAA-AAAA');
    await doc.getByLabel('Nombre de usuario').fill('maestra');
    await doc.getByLabel('Contraseña', { exact: true }).fill('secreta123');
    await doc.getByLabel('Repite la contraseña').fill('secreta123');
    await doc.getByRole('button', { name: 'Crear la cuenta' }).click();
    await doc.getByText('El código de instalación no es correcto').waitFor();
    fallos.splice(0, fallos.length, ...fallos.filter((f) => !f.includes('403')));
    await foto(doc, '00-instalacion');
    await doc.getByLabel('Código de instalación').fill(process.env.CODIGO);
    await doc.getByRole('button', { name: 'Crear la cuenta' }).click();
    await doc.getByText('Cuenta creada. Entra con el usuario').waitFor();
    paso('primera instalación con el código del servidor');
    await doc.goto(BASE + '/setup');
    await doc.getByText('Esta instalación ya está hecha').waitFor();
  } else {
    // Servidor de desarrollo con el registro abierto: alta por la API
    const r = await fetch(`${API}/api/auth/register`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username: 'maestra', password: 'secreta123' }) });
    if (!r.ok) throw new Error('registro: ' + r.status);
  }
  await doc.goto(BASE + '/'); await foto(doc, '01-portada');

  // Cambio de idioma: la portada se muestra en galego y el documento lo declara; se vuelve al castellano
  const enGalego = fs.readFileSync(require('path').join(__dirname, '../frontend/src/i18n/gl.js'), 'utf8').match(/'portada\.elige':\s*['"](.+?)['"],/)[1];
  await doc.getByLabel('Idioma').selectOption('gl');
  await doc.getByRole('heading', { name: enGalego }).waitFor();
  if (await doc.evaluate(() => document.documentElement.lang) !== 'gl') throw new Error('el documento no declara el idioma elegido');
  await foto(doc, '01b-portada-galego');
  await doc.locator('.qz-idioma select').selectOption('es');
  await doc.getByRole('heading', { name: 'Elige tu entrada' }).waitFor();
  paso('cambio de idioma (galego y vuelta)');
  await doc.getByRole('button', { name: /Docente/ }).click();
  await doc.getByLabel('Usuario o correo').fill('maestra');
  await doc.getByLabel(/Contraseña/).fill('secreta123');
  await foto(doc, '02-acceso-docente');
  await doc.getByRole('button', { name: /entrar|iniciar/i }).click();
  await doc.getByRole('heading', { name: 'Aulas y partidas' }).waitFor();
  paso('docente dentro');

  await doc.getByLabel('Nombre del aula').fill('6.º A');
  await doc.getByRole('button', { name: 'Crear aula' }).click();
  await doc.getByRole('heading', { name: '6.º A' }).waitFor();
  await doc.getByText('Nueva partida en esta aula').click();
  await doc.getByLabel('Nombre de la partida').fill('Repaso del trimestre');
  await doc.getByLabel('Mínimo de preguntas por área').fill('1');
  await doc.getByLabel('Opciones por pregunta').fill('3');
  await doc.getByLabel('Preguntas por ronda').fill('2');
  await doc.getByRole('button', { name: 'Crear partida' }).click();
  await doc.getByRole('link', { name: 'Repaso del trimestre' }).waitFor();
  await foto(doc, '03-panel-docente');
  await doc.getByRole('link', { name: 'Repaso del trimestre' }).click();
  await doc.getByRole('heading', { name: 'Repaso del trimestre' }).waitFor();
  paso('aula y partida creadas');

  await doc.getByLabel('Nombre del área').fill('El cuerpo humano');
  await doc.getByRole('button', { name: 'Añadir área' }).click();
  await doc.getByText('El cuerpo humano').first().waitFor();
  for (const equipo of ['Los Rayos', 'Los Truenos']) {
    await doc.getByLabel('Nombre del equipo').fill(equipo);
    await doc.getByRole('button', { name: 'Añadir equipo' }).click();
    await doc.getByRole('rowheader', { name: equipo }).waitFor();
  }
  const pines = await doc.locator('td .qz-pin').allTextContents();
  if (pines.length !== 2 || !pines.every((p) => /^\d{6}$/.test(p))) throw new Error('PIN inesperados: ' + pines);
  await foto(doc, '04-partida-docente');
  paso('área y equipos creados, PIN ' + pines.map(() => '******').join(' '));

  // Equipo 1 escribe dos preguntas
  const rayos = await nueva(1024, 768);
  await rayos.goto(BASE + '/team/login');
  await foto(rayos, '05-entrada-equipo');
  await rayos.getByLabel('PIN del equipo').fill('999999');
  await rayos.getByRole('button', { name: 'Entrar' }).click();
  await rayos.getByRole('alert').waitFor();
  fallos.splice(0, fallos.length, ...fallos.filter((f) => !f.includes('401')));   // el 401 del PIN malo es esperado
  await rayos.getByLabel('PIN del equipo').fill(pines[0]);
  await rayos.getByRole('button', { name: 'Entrar' }).click();
  await rayos.getByRole('heading', { name: 'Equipo Los Rayos' }).waitFor();
  const escribir = async (p, texto, ops, correcta) => {
    await p.getByLabel('Pregunta', { exact: true }).fill(texto);
    for (let i = 0; i < ops.length; i++) await p.getByLabel(`Respuesta ${'ABC'[i]}`).fill(ops[i]);
    await p.getByRole('button', { name: /Marcar como correcta|Es la correcta/ }).nth(correcta).click();
    await p.getByLabel('Explicación', { exact: true }).fill('Lo hemos comprobado en el libro de clase.');   // obligatoria desde la 1.1.0
  };
  await escribir(rayos, '¿Cuántos huesos tiene un adulto?', ['206', '106', '306'], 0);
  await rayos.getByLabel('Pista (opcional)').fill('Son más de doscientos.');   // comodín «Pista» (1.3.0)
  await rayos.getByText('Así queda vuestra pregunta en la base de datos').waitFor();   // panel de código (1.5.1)
  await foto(rayos, '06-sala-equipo');
  await rayos.getByRole('button', { name: 'Enviar al docente' }).click();
  await rayos.getByText('Pregunta enviada').waitFor();
  await escribir(rayos, '¿Qué órgano bombea la sangre?', ['El hígado', 'El corazon', 'El pulmón'], 1);
  await rayos.getByRole('button', { name: 'Enviar al docente' }).click();
  await rayos.locator('article.qz-pregunta').nth(1).waitFor();
  paso('equipo 1: dos preguntas enviadas');

  // Docente: aprueba una y devuelve la otra
  const tarjeta0 = (p, texto) => p.locator('article.qz-pregunta', { hasText: texto });
  await doc.reload();
  await doc.getByRole('button', { name: /Pendientes · 2/ }).waitFor();
  await foto(doc, '07-revision');
  await tarjeta0(doc, 'huesos').getByText('Son más de doscientos.').waitFor();   // el docente ve la pista
  const tarjeta = (texto) => doc.locator('article.qz-pregunta', { hasText: texto });
  await tarjeta('huesos').getByRole('button', { name: 'Aprobar' }).click();
  await doc.getByRole('button', { name: /Pendientes · 1/ }).waitFor();
  await tarjeta('bombea').getByRole('button', { name: 'Devolver con comentario' }).click();
  await doc.getByLabel('Qué debe corregir el equipo').fill('Falta la tilde en «corazón».');
  await doc.getByRole('button', { name: 'Devolver al equipo' }).click();
  await doc.getByRole('button', { name: /Devueltas · 1/ }).waitFor();
  await doc.getByText('Lista para jugar').waitFor();
  await foto(doc, '07b-partida-lista');
  paso('docente: una aprobada, una devuelta; partida lista');

  // Equipo 1 corrige la devuelta
  await rayos.reload();
  await rayos.getByText('Falta la tilde').first().waitFor();
  await rayos.getByRole('button', { name: 'Corregir y volver a enviar' }).click();
  await rayos.getByRole('heading', { name: 'Corregid la pregunta' }).waitFor();
  await rayos.getByLabel('Respuesta B').fill('El corazón');
  await rayos.getByRole('button', { name: 'Enviar al docente' }).click();
  await rayos.getByText('Pregunta enviada').waitFor();
  await doc.reload();
  await doc.getByRole('button', { name: /Pendientes · 1/ }).waitFor();
  await tarjeta('bombea').getByRole('button', { name: 'Aprobar' }).click();
  await doc.getByRole('button', { name: /Aprobadas · 2/ }).waitFor();
  paso('corrección reenviada y aprobada');

  // Borrador: lo que se está escribiendo sobrevive a una recarga
  await rayos.getByLabel('Pregunta', { exact: true }).fill('¿Pregunta a medio escribir?');
  await rayos.reload();
  await rayos.getByText('Hemos recuperado lo que estabais escribiendo.').waitFor();
  if (await rayos.getByLabel('Pregunta', { exact: true }).inputValue() !== '¿Pregunta a medio escribir?') throw new Error('el borrador no se ha recuperado');

  // Sin conexión: la pregunta se guarda en el navegador y se envía sola al volver la red
  const antes = fallos.length;
  await rayos.context().setOffline(true);
  await rayos.getByText('Sin conexión.').waitFor();
  await escribir(rayos, '¿Pregunta escrita sin red?', ['Sí', 'No', 'Quizá'], 0);
  await rayos.getByRole('button', { name: 'Enviar al docente' }).click();
  await rayos.getByText('No hay conexión: la pregunta se ha guardado').waitFor();
  await rayos.getByRole('heading', { name: 'Pendientes de enviar: 1' }).waitFor();
  await foto(rayos, '06b-sin-conexion');
  // La app abre sin red desde la copia guardada en el navegador (solo en la versión compilada)
  const conCopia = await rayos.evaluate(() => navigator.serviceWorker?.getRegistration().then((r) => Boolean(r?.active)) ?? false);
  if (conCopia) {
    await rayos.reload();
    await rayos.getByText('Sin conexión.').waitFor();
    await rayos.getByRole('link', { name: 'EDUmind Quiz' }).waitFor();
  }
  await rayos.context().setOffline(false);
  await rayos.reload();
  await rayos.locator('article.qz-pregunta', { hasText: '¿Pregunta escrita sin red?' }).waitFor();
  if (await rayos.getByRole('heading', { name: /Pendientes de enviar/ }).count()) throw new Error('la bandeja no se ha vaciado');
  fallos.length = antes;      // los fallos de red de este tramo son los esperados
  paso(`borrador recuperado y envío diferido sin conexión${conCopia ? ' (la app abre sin red)' : ''}`);

  // Equipo 2 juega una ronda (en móvil)
  const truenos = await nueva(390, 800);
  await truenos.goto(BASE + '/team/login');
  await truenos.getByLabel('PIN del equipo').fill(pines[1]);
  await truenos.getByRole('button', { name: 'Entrar' }).click();
  let cuerpoRonda = '';
  truenos.on('response', async (res) => { if (res.url().endsWith('/api/game/round') && res.request().method() === 'POST') cuerpoRonda += await res.text(); });
  // La sala en reposo no debe pedir nada al servidor (un bucle de repintado se delataría aquí o en el DOM)
  await truenos.getByRole('link', { name: 'Jugar una ronda' }).waitFor();
  await truenos.evaluate(() => { window.__cambios = 0; new MutationObserver((m) => { window.__cambios += m.length; }).observe(document.body, { subtree: true, childList: true, attributes: true, characterData: true }); });
  let peticiones = 0;
  const contar = () => { peticiones += 1; };
  truenos.on('request', contar);
  await truenos.waitForTimeout(1500);
  truenos.off('request', contar);
  const cambios = await truenos.evaluate(() => window.__cambios);
  if (peticiones > 0 || cambios > 5) throw new Error(`la sala del equipo no está en reposo: ${peticiones} peticiones y ${cambios} cambios en 1,5 s`);
  await truenos.getByRole('link', { name: 'Jugar una ronda' }).click();
  await truenos.getByText('Pregunta 1 de 2').waitFor();
  const visible = await truenos.locator('main').innerText();
  const m = visible.match(/.{0,40}(correct_option_index|correcta).{0,40}/i);
  if (m) fallos.push('la página de juego menciona la respuesta antes de contestar: ' + m[0]);
  await foto(truenos, '08-ronda-movil');
  if (!cuerpoRonda || /correct|explanation/.test(cuerpoRonda)) fallos.push('la respuesta de /game/round lleva la solución: ' + cuerpoRonda.slice(0, 200));
  const correctas = { huesos: '206', bombea: 'El corazón' };
  for (let n = 1; n <= 2; n++) {
    const texto = await truenos.locator('h1.ea-enunciado').textContent();
    const buena = texto.includes('huesos') ? correctas.huesos : correctas.bombea;
    // La primera se acierta; la segunda se falla a propósito
    if (n === 1) {
      // Comodín 50/50: quita una incorrecta (de tres opciones) y ya no se puede usar más en la ronda
      await truenos.getByRole('button', { name: '50/50' }).click();
      await truenos.locator('.ea-descartada').waitFor();
      if (await truenos.locator('.ea-descartada', { hasText: buena }).count()) throw new Error('el 50/50 ha quitado la correcta');
      await truenos.getByText('Usado en esta pregunta').waitFor();
    } else {
      await truenos.getByText('Ya usado en esta ronda').first().waitFor();
    }
    // Comodín «Pista»: solo la pregunta de los huesos tiene
    if (texto.includes('huesos')) {
      await truenos.getByRole('button', { name: 'Pista', exact: true }).click();
      await truenos.getByText('Son más de doscientos.').waitFor();
    } else if (await truenos.getByRole('button', { name: 'Pista', exact: true }).isEnabled()) {
      throw new Error('se puede pedir pista en una pregunta que no la tiene: ' + texto + ' · ' + (await truenos.locator('.ea-comodines').innerText()).replace(/\n/g, ' | '));
    }
    const boton = n === 1 ? truenos.locator('.ea-opcion', { hasText: buena }) : truenos.locator('.ea-opcion:not(.ea-descartada)').filter({ hasNotText: buena }).first();
    await boton.click();
    // Sin semáforo no se puede responder
    if (await truenos.getByRole('button', { name: 'Responder' }).isEnabled()) throw new Error('se puede responder sin marcar el semáforo');
    // Brújula: verde y acierto (8 puntos), rojo y fallo (3 puntos)
    await truenos.getByRole('button', { name: n === 1 ? /Lo sabemos/ : /No estamos seguros/ }).click();
    await truenos.getByRole('button', { name: 'Responder' }).click();
    await truenos.getByText(n === 1 ? '¡Correcto!' : 'No era esa').waitFor();
    await truenos.getByText(n === 1 ? 'Brújula +8' : 'Brújula +3').waitFor();
    // Valorar la pregunta (opcional): la primera, confusa; la segunda, muy fácil
    await truenos.getByRole('button', { name: n === 1 ? 'Confusa' : 'Muy fácil', exact: true }).click();
    await truenos.getByText('Guardada. Podéis cambiarla si queréis.').waitFor();
    if (n === 2) await foto(truenos, '09-correccion-movil');
    await truenos.getByRole('button', { name: n === 1 ? 'Siguiente pregunta' : 'Ver el resultado' }).click();
    // La siguiente se pide al servidor (así empieza su tiempo): se espera a que salga
    if (n === 1) await truenos.locator('.ea-correccion').waitFor({ state: 'detached' });
  }
  paso('comodines: 50/50 y pista del autor');
  await truenos.getByLabel('Aciertos: 1 de 2').waitFor();
  await truenos.getByLabel('Brújula: 11 de 16').waitFor();
  await foto(truenos, '10-resultado-movil');
  await truenos.getByRole('link', { name: 'Ver el marcador' }).click();
  await truenos.getByText('vosotros').waitFor();
  await foto(truenos, '11-marcador-equipo');
  paso('equipo 2: ronda jugada, 1 de 2');

  // Marcador para proyectar
  await doc.getByRole('link', { name: 'Marcador para proyectar' }).click();
  await doc.getByRole('cell', { name: /Los Truenos/ }).waitFor();
  await doc.getByRole('cell', { name: '1 / 2' }).first().waitFor();
  await foto(doc, '12-marcador-proyector');

  // Las dos sesiones conviven en el mismo navegador
  await doc.goto(BASE + '/team/login');
  await doc.getByLabel('PIN del equipo').fill(pines[0]);
  await doc.getByRole('button', { name: 'Entrar' }).click();
  await doc.getByRole('heading', { name: 'Equipo Los Rayos' }).waitFor();
  // El equipo autor ve qué opinan los demás de sus preguntas
  await doc.getByRole('heading', { name: 'Qué opinan de vuestras preguntas' }).waitFor();
  await doc.getByText('Confusa: 1').waitFor();
  await doc.getByText('Muy fácil: 1').waitFor();
  await foto(doc, '12b-valoraciones-equipo');
  await doc.goto(BASE + '/teacher/dashboard');
  await doc.getByRole('link', { name: 'Repaso del trimestre' }).waitFor();
  paso('sesión de docente y de equipo a la vez en un navegador; el equipo autor ve las valoraciones');

  // Datos de la partida: caducidad, exportar e importar
  await doc.getByRole('link', { name: 'Repaso del trimestre' }).click();
  await doc.getByText(/se borrará sola el 31 de agosto de \d{4}/).waitFor();
  // Valoraciones en el panel del docente, con la autoría
  await doc.getByRole('heading', { name: 'Valoraciones de las preguntas' }).waitFor();
  await doc.locator('#sec-valoraciones').locator('xpath=..').getByText('Confusa: 1').waitFor();
  paso('docente: valoraciones de las preguntas');
  const bajar = async (boton) => {
    const [descarga] = await Promise.all([doc.waitForEvent('download'), boton.click()]);
    const ruta = `${DIR}/${descarga.suggestedFilename()}`;
    await descarga.saveAs(ruta);
    return ruta;
  };
  const filaBanco = doc.locator('li.qz-fila', { hasText: 'Banco de preguntas' });
  const rutaBanco = await bajar(filaBanco.getByRole('button', { name: 'Descargar JSON' }));
  const banco = JSON.parse(fs.readFileSync(rutaBanco, 'utf8'));
  if (banco.format !== 'edumind-quiz' || banco.kind !== 'bank' || banco.questions.length !== 2) throw new Error('banco exportado inesperado');
  if (!rutaBanco.endsWith('repaso-del-trimestre-banco.json')) throw new Error('nombre de fichero: ' + rutaBanco);
  const rutaCsv = await bajar(filaBanco.getByRole('button', { name: 'Descargar CSV' }));
  if (!fs.readFileSync(rutaCsv, 'utf8').includes('area;pregunta;opcion_a')) throw new Error('CSV inesperado');
  const rutaCompleta = await bajar(doc.locator('li.qz-fila', { hasText: 'Partida completa' }).getByRole('button', { name: 'Descargar JSON' }));
  const completa = fs.readFileSync(rutaCompleta, 'utf8');
  if (pines.some((p) => completa.includes(p))) throw new Error('la exportación completa lleva un PIN');
  await foto(doc, '13-datos-partida');
  // Importar el mismo banco: nada nuevo, las dos están repetidas
  await doc.locator('#datos-fichero').setInputFiles(rutaBanco);
  await doc.getByText('Preguntas importadas: 0.').waitFor();
  await doc.getByText(/repetidas: 2/).waitFor();
  // Importar una pregunta nueva en un área nueva
  const nuevo = `${DIR}/banco-nuevo.json`;
  fs.writeFileSync(nuevo, JSON.stringify({ format: 'edumind-quiz', version: 1, questions: [{ area: 'Alimentación', text: '¿Cuántas comidas se recomiendan al día?', options: ['Cinco', 'Una', 'Diez'], correct_option_index: 0 }] }));
  await doc.locator('#datos-fichero').setInputFiles(nuevo);
  await doc.getByText('Preguntas importadas: 1.').waitFor();
  await doc.getByText('Preguntas importadas en el juego: 1').waitFor();
  await doc.locator('li.qz-fila', { hasText: 'Alimentación' }).first().waitFor();
  fs.writeFileSync(`${DIR}/no-es.json`, 'esto no es json');
  await doc.locator('#datos-fichero').setInputFiles(`${DIR}/no-es.json`);
  await doc.getByText('Ese fichero no es un JSON válido.').waitFor();
  paso('exportar (JSON, CSV, completa sin PIN) e importar');

  // Pie: responsable de los datos de la instalación (si el servidor lo tiene configurado)
  if (process.env.RESPONSABLE) await doc.locator('footer').getByText(process.env.RESPONSABLE).waitFor();

  // Cuenta: exportar todo y cambiar la contraseña
  await doc.getByRole('link', { name: /maestra/ }).click();
  await doc.getByRole('heading', { name: 'Mi cuenta y mis datos' }).waitFor();
  const [todo] = await Promise.all([doc.waitForEvent('download'), doc.getByRole('button', { name: 'Descargar todos mis datos' }).click()]);
  if (todo.suggestedFilename() !== 'edumind-quiz-maestra.json') throw new Error('nombre: ' + todo.suggestedFilename());
  await doc.getByLabel('Contraseña actual').fill('secreta123');
  await doc.getByLabel('Contraseña nueva', { exact: true }).fill('otraclave456');
  await doc.getByLabel('Repite la contraseña nueva').fill('otraclave456');
  await doc.getByRole('button', { name: 'Cambiar contraseña' }).click();
  await doc.getByText('Contraseña cambiada.').waitFor();
  await foto(doc, '14-cuenta');
  paso('cuenta: datos descargados y contraseña cambiada');
  await doc.goto(BASE + '/teacher/dashboard');

  // Borrado con confirmación en dos pasos
  await doc.getByRole('button', { name: 'Borrar aula' }).click();
  await doc.getByRole('button', { name: 'Sí, seguro' }).click();
  await doc.getByText('Todavía no tienes ninguna aula').waitFor();
  paso('aula borrada');

  // Con la partida borrada, la sesión del equipo deja de valer y vuelve a la entrada con aviso
  await truenos.goto(BASE + '/team');
  await truenos.getByText('Vuestra sesión ha caducado').waitFor();
  // Las peticiones en curso se cortan al redirigir: es lo esperado
  fallos.splice(0, fallos.length, ...fallos.filter((f) => !f.includes('401') && !f.includes('/api/student/')));
  paso('sesión caducada: aviso y vuelta a la entrada');

  // «Salir» lleva a la portada; se vuelve a entrar con la contraseña nueva
  await doc.goto(BASE + '/teacher/dashboard');
  await doc.getByRole('button', { name: 'Salir' }).click();
  await doc.getByRole('heading', { name: /Quiz/ }).first().waitFor();
  if (new URL(doc.url()).pathname !== '/') throw new Error('«Salir» no lleva a la portada: ' + doc.url());
  await doc.getByRole('button', { name: /Docente/ }).click();
  await doc.getByLabel('Usuario o correo').fill('maestra');
  await doc.getByLabel(/Contraseña/).fill('otraclave456');
  await doc.getByRole('button', { name: /entrar|iniciar/i }).click();
  await doc.getByRole('heading', { name: 'Aulas y partidas' }).waitFor();

  // Borrar la cuenta: pide la contraseña y vuelve a la portada
  await doc.goto(BASE + '/teacher/account');
  await doc.getByRole('button', { name: 'Borrar mi cuenta' }).click();
  await doc.getByLabel('Escribe tu contraseña para confirmar').fill('secreta123');     // la antigua: no vale
  await doc.getByRole('button', { name: 'Borrar la cuenta para siempre' }).click();
  await doc.getByText('La contraseña actual no es correcta.').waitFor();
  fallos.splice(0, fallos.length, ...fallos.filter((f) => !f.includes('403')));
  await doc.getByLabel('Escribe tu contraseña para confirmar').fill('otraclave456');
  await doc.getByRole('button', { name: 'Borrar la cuenta para siempre' }).click();
  await doc.getByRole('heading', { name: /Quiz/ }).first().waitFor();
  if (new URL(doc.url()).pathname !== '/') throw new Error('tras borrar la cuenta no se vuelve a la portada: ' + doc.url());
  const entra = await fetch(`${API}/api/auth/token`, { method: 'POST', body: new URLSearchParams({ username: 'maestra', password: 'otraclave456' }) });
  if (entra.status !== 401) throw new Error('la cuenta borrada aún puede entrar');
  paso('cuenta borrada');

  await nav.close();
  console.log(fallos.length ? 'ERRORES DE NAVEGADOR:\n' + [...new Set(fallos)].join('\n') : 'Sin errores de consola ni de red.');
  process.exit(fallos.length ? 1 : 0);
})().catch(async (e) => { try { for (const c of globalThis.__nav.contexts()) for (const p of c.pages()) { console.error('  página en', p.url()); await p.screenshot({ path: `${DIR}/fallo-${c.pages().indexOf(p)}-${globalThis.__nav.contexts().indexOf(c)}.png` }); } } catch { /* sin navegador */ } if (fallos.length) console.error('  errores del navegador:\n   ' + [...new Set(fallos)].slice(0, 8).join('\n   ')); console.error('FALLO:', e.message.split('\n').slice(0, 6).join('\n')); process.exit(2); });
