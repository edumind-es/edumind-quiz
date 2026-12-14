import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'
import { createHash } from 'node:crypto'

const { version } = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8'))

// Lista todos los ficheros de una carpeta (para la copia sin conexión)
function ficheros(carpeta, base = carpeta) {
  return readdirSync(carpeta).flatMap((nombre) => {
    const ruta = join(carpeta, nombre)
    return statSync(ruta).isDirectory() ? ficheros(ruta, base) : ['/' + relative(base, ruta).split('\\').join('/')]
  })
}

// Genera sw.js al compilar: el «service worker» que guarda la app en el navegador
// para que abra sin conexión. Sabe exactamente qué ficheros tiene esta versión.
function copiaSinConexion() {
  return {
    name: 'quiz-copia-sin-conexion',
    apply: 'build',
    generateBundle(_opciones, paquete) {
      const compilados = Object.keys(paquete).filter((f) => !f.endsWith('.map')).map((f) => '/' + f)
      const publicos = ficheros(new URL('./public', import.meta.url).pathname).filter((f) => f !== '/sw.js')
      const lista = [...new Set(['/', ...compilados.filter((f) => f !== '/index.html'), ...publicos])]
      const plantilla = readFileSync(new URL('./src/sw.plantilla.js', import.meta.url), 'utf8')
      this.emitFile({
        type: 'asset',
        fileName: 'sw.js',
        // La huella cambia si cambia cualquier fichero: así una recompilación sin subir versión también renueva la copia
        source: plantilla.replace('__VERSION__', `${version}-${createHash('sha256').update(lista.join('|')).digest('hex').slice(0, 8)}`).replace('__FICHEROS__', JSON.stringify(lista, null, 2)),
      })
    },
  }
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), copiaSinConexion()],
  define: { __APP_VERSION__: JSON.stringify(version) },
  // En desarrollo, /api se redirige al backend local: mismo origen, sin CORS.
  // Otro puerto: QUIZ_API=http://127.0.0.1:8010 npm run dev
  server: {
    proxy: {
      '/api': process.env.QUIZ_API || 'http://127.0.0.1:8003',
    },
  },
})
