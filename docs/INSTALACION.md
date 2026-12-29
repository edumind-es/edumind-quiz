# Instalar EDUmind Quiz en tu centro

Esta guía es para quien administra los equipos del centro (coordinación TIC). Al
terminar tendrás la app funcionando en un servidor tuyo, con los datos guardados en él y
sin depender de nadie más.

**Qué necesitas:** un equipo que esté encendido cuando se use la app (un servidor del
centro, una máquina virtual, un mini PC o una Raspberry Pi 4 o superior) con Linux y
1 GB de memoria libre. Para una prueba vale tu propio portátil.

**Qué vas a instalar:** un solo programa que escucha en un puerto. Dentro van la app, su
base de datos (un fichero) y sus copias de seguridad. No hay servicios externos, ni
analítica, ni conexión con edumind.es.

Hay dos caminos. Si puedes usar Docker, es el más corto.

---

## 1. Con Docker (recomendado)

Necesitas [Docker Engine](https://docs.docker.com/engine/install/) con el complemento
Compose (viene incluido en las instalaciones actuales) y `git`.

```bash
git clone https://github.com/edumind-es/edumind-quiz.git
```

```bash
cd edumind-quiz
```

```bash
docker compose up -d --build
```

La primera vez tarda unos minutos porque construye la imagen. Cuando termine:

```bash
docker compose logs quiz
```

En el registro verás un recuadro como este:

```
==============================================================
  EDUmind Quiz · primera instalación
  Todavía no hay ninguna cuenta de docente.
  Código de instalación:  K7WM-3PXA
  Abre la app en el navegador y elige «Primera instalación».
==============================================================
```

Abre `http://127.0.0.1:8080` en el navegador **de ese mismo equipo**, pulsa «Hacer la
primera instalación», escribe el código y elige tu usuario y tu contraseña. Ya está.

> El código existe para que no pueda crear la primera cuenta cualquiera que llegue antes
> a la dirección: hace falta ver el registro del servidor. En cuanto hay una cuenta, deja
> de valer.

### Que la usen desde otros equipos

Por defecto la app solo escucha en el propio equipo. Elige una de estas dos formas:

**a) Dentro de la red del centro, sin dominio.** Copia `.env.example` a `.env` y deja así
estas dos líneas:

```
QUIZ_BIND=0.0.0.0
FORWARDED_ALLOW_IPS=
```

```bash
docker compose up -d
```

El alumnado entra en `http://IP-DEL-SERVIDOR:8080`. Es la opción más sencilla y los
datos no salen del centro, pero **el tráfico va sin cifrar**: úsala solo en una red de
confianza (la del centro), nunca abierta a Internet.

**b) Con dominio y HTTPS, detrás de un proxy.** Deja la configuración por defecto (la app
escucha solo en `127.0.0.1:8080`) y pon delante un proxy que ponga el certificado. Con
[Caddy](https://caddyserver.com), que obtiene y renueva el certificado solo, basta este
`Caddyfile`:

```
quiz.micentro.example {
    reverse_proxy 127.0.0.1:8080
}
```

Con nginx (el certificado, con `certbot`):

```nginx
server {
    server_name quiz.micentro.example;
    listen 443 ssl;
    # ssl_certificate y ssl_certificate_key: los pone certbot

    add_header Strict-Transport-Security "max-age=31536000" always;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Es todo lo que hace falta: la propia app sirve sus páginas, limita los intentos de
acceso y envía las cabeceras de seguridad. Si la app va a ser accesible desde Internet,
esta es la única opción válida.

### Personalizar

Copia `.env.example` a `.env` (en la carpeta del `docker-compose.yml`), cambia lo que
necesites y aplica con `docker compose up -d`. Lo más importante:

| Variable | Para qué |
|---|---|
| `DATA_CONTROLLER`, `CONTACT_EMAIL`, `PRIVACY_URL`, `LEGAL_URL` | Quién responde de los datos y vuestros textos legales. Se muestran en el pie. |
| `PURGE_DAY` | Día (`MM-DD`) en que se borran solas las partidas no archivadas. Por defecto `08-31`; `no` para que no se borren. |
| `BACKUP_KEEP` | Copias diarias que se conservan (14). |
| `ALLOW_TEACHER_REGISTRATION` | `true` para que más docentes se den de alta. Ábrelo un rato y vuelve a cerrarlo. |

### Dónde están los datos

En el volumen de Docker `quiz_data` (dentro del contenedor, `/data`): la base de datos
`edumind_quiz.db`, la carpeta `backups/` con una copia por día y la clave `secret_key`
que firma las sesiones (se genera sola en el primer arranque). Para sacar una copia fuera
del servidor:

```bash
docker compose cp quiz:/data/backups ./copias-quiz
```

Restaurar una copia y más detalles: [COPIAS_DE_SEGURIDAD.md](COPIAS_DE_SEGURIDAD.md).

### Actualizar

```bash
git pull
```

```bash
docker compose up -d --build
```

La base de datos se actualiza sola al arrancar. Antes de actualizar, lee el apartado «Al
actualizar» de la versión nueva en [CHANGELOG.md](../CHANGELOG.md). Los datos están en el
volumen: no se pierden al reconstruir la imagen.

### Desinstalar

`docker compose down` para la app y conserva los datos. Para **borrarlo todo, datos
incluidos**:

```bash
docker compose down -v
```

---

## 2. Sin Docker

Necesitas Python 3.11 o superior (mejor 3.15, que es con el que se prueba la imagen),
Node.js 22 o superior (solo para compilar; la imagen se compila con el 26) y `git`.
Los ejemplos usan `/opt/edumind_quiz` para el programa y `/var/lib/edumind_quiz` para
los datos.

```bash
sudo useradd --system --home-dir /opt/edumind_quiz --shell /usr/sbin/nologin quiz
```

```bash
sudo git clone https://github.com/edumind-es/edumind-quiz.git /opt/edumind_quiz
```

```bash
sudo install -d -o quiz -g quiz -m 700 /var/lib/edumind_quiz
```

Compila la interfaz:

```bash
cd /opt/edumind_quiz/frontend && sudo npm ci && sudo npm run build
```

Instala el servidor en un entorno propio:

```bash
cd /opt/edumind_quiz/backend && sudo python3 -m venv venv && sudo venv/bin/pip install -r requirements.txt
```

Instala y arranca el servicio (el fichero de ejemplo ya apunta a estas carpetas):

```bash
sudo cp /opt/edumind_quiz/edumind_quiz_backend.service /etc/systemd/system/edumind_quiz.service
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now edumind_quiz
```

El código de la primera instalación está en el registro:

```bash
sudo journalctl -u edumind_quiz | grep -A1 "primera instalación"
```

La app queda en `http://127.0.0.1:8003`. Para abrirla a otros equipos, ponle delante un
proxy como en el apartado anterior (cambiando el puerto 8080 por 8003).

Para personalizarla, crea `/opt/edumind_quiz/backend/.env` a partir de
`backend/.env.example`. No hace falta poner `SECRET_KEY`: con `DATA_DIR` definido (lo
hace el servicio) se genera sola.

**Actualizar:** `sudo git -C /opt/edumind_quiz pull`, repite los pasos de compilar la
interfaz e instalar el servidor, y `sudo systemctl restart edumind_quiz`.

---

## 3. Comprobar que funciona

```bash
curl http://127.0.0.1:8080/api/health
```

Debe responder `{"status":"ok","database":"ok","version":"…"}`. Esa dirección sirve
también para vigilar el servicio desde una herramienta de monitorización.

## 4. Si algo falla

| Qué pasa | Qué mirar |
|---|---|
| No arranca | `docker compose logs quiz` (o `journalctl -u edumind_quiz`). Los errores de configuración dicen qué variable está mal y qué valor espera. |
| «No encuentro el código de instalación» | Solo aparece mientras no hay ninguna cuenta. Reinicia el servicio para que lo escriba otra vez (`docker compose restart quiz`) y vuelve a mirar el registro. |
| He perdido la contraseña de la única cuenta | No hay recuperación por correo. Con otra cuenta de docente no se puede cambiar la de otro. La salida es restaurar una copia o empezar de cero. Guardad la contraseña en el gestor del centro. |
| «Demasiados intentos fallidos» a toda la clase | El límite es por dirección IP y detrás de un proxy mal configurado todos parecen el mismo equipo. Comprueba que el proxy envía `X-Forwarded-For`. |
| El pie dice que no hay responsable de los datos | Falta `DATA_CONTROLLER` en `.env`. |

## 5. Lo que te toca a ti

Instalar la app te convierte en **responsable de los datos** que guarde. La app ayuda
(no pide datos del alumnado, borra las partidas a fin de curso, deja exportar y borrar),
pero hay cosas que solo puedes hacer tú:

- Poner vuestros textos legales y el contacto en el pie.
- Sacar las copias de seguridad fuera del servidor.
- Usar HTTPS si la app sale de la red del centro.
- Mantener al día el sistema y actualizar la app cuando salga una versión con correcciones
  de seguridad.

Qué guarda exactamente la app: [PRIVACY.md](../PRIVACY.md).
