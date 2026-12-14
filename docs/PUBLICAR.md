# Publicar una versión

Pasos para sacar una versión (por ejemplo, la 1.0.0). Los hace quien mantiene el
proyecto; nada de esto ocurre solo.

## 1. Antes

- [ ] Las traducciones marcadas «en revisión» que ya se hayan revisado pierden la marca
      (`frontend/src/i18n/index.js`) y se anota en [TRADUCCIONES.md](TRADUCCIONES.md).
- [ ] `CHANGELOG.md` tiene la sección de la versión, con su apartado «Al actualizar» si
      quien administra una instalación debe hacer algo.
- [ ] Las decisiones nuevas están en `DECISIONES.md`.

## 2. Poner el número de versión

El número se escribe en **cuatro sitios** (la publicación de la imagen comprueba que los
dos primeros coinciden con la etiqueta):

| Fichero | Qué |
|---|---|
| `backend/app/version.py` | `VERSION = "1.0.0"` |
| `frontend/package.json` | `"version": "1.0.0"` (y las dos primeras apariciones en `package-lock.json`: `npm install --package-lock-only` las pone solas) |
| `publiccode.yml` | `softwareVersion` y `releaseDate` |
| `README.md` | la línea «Versión del código» |

Comprobación rápida de que no queda ninguno atrás:

```bash
grep -rn "1.0.0-rc.2" backend/app/version.py frontend/package.json publiccode.yml README.md
```

## 3. Comprobar

```bash
cd backend && python -m pytest -q
```

```bash
cd frontend && npm ci && npm run lint && npm run i18n && npm run build
```

```bash
docker compose up -d --build
```

Con la app arrancada, el recorrido completo y el análisis de accesibilidad (necesitan
Playwright y axe-core instalados aparte; ver el README):

```bash
node e2e/flujo.cjs
```

```bash
node e2e/accesibilidad.cjs
```

## 4. Publicar

```bash
git tag -a v1.0.0 -m "EDUmind Quiz 1.0.0"
```

```bash
git push origin main --follow-tags
```

Al llegar la etiqueta a GitHub, el flujo «Publicar imagen» construye la imagen para
equipos x86 y ARM y la sube a `ghcr.io/edumind-es/edumind-quiz`. Las versiones candidatas
(`-rc`) no mueven la etiqueta `latest`.

Después, en GitHub: crear la «Release» a partir de la etiqueta y pegar la sección del
`CHANGELOG.md`.

## 5. Después

- [ ] Comprobar que la CI de la etiqueta está en verde y que la imagen aparece en el
      registro. La primera vez hay que hacer **público** el paquete desde la página del
      paquete en GitHub.
- [ ] Actualizar quiz.edumind.es siguiendo el apartado «Al actualizar» del registro de
      cambios, con copia previa de la base de datos.
- [ ] Si la versión corrige un fallo de seguridad, avisar a quien se sepa que tiene una
      instalación.

## Dónde se publica

El desarrollo se hace en un repositorio privado y se publica en
<https://github.com/edumind-es/edumind-quiz>. El repositorio no contiene secretos, bases
de datos ni configuración de ningún servidor: `.gitignore` excluye `.env`, `*.db`,
`backups/` y `token.json`. Antes de publicar por primera vez una rama con historial,
conviene repasar que el historial tampoco los contiene.
