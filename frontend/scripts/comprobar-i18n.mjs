// Comprueba que cada idioma tiene exactamente las mismas claves que el castellano,
// con los mismos huecos ({n}, {nombre}…) y sin textos vacíos.
// Uso: npm run i18n
import { readdirSync } from 'node:fs'

const carpeta = new URL('../src/i18n/', import.meta.url)
const es = (await import(new URL('es.js', carpeta))).default
const huecos = (texto) => [...String(texto).matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(',')

let fallos = 0
for (const fichero of readdirSync(carpeta).filter((f) => /^[a-z]{2}\.js$/.test(f) && f !== 'es.js')) {
  const dic = (await import(new URL(fichero, carpeta))).default
  const problemas = []
  for (const clave of Object.keys(es)) {
    if (!(clave in dic)) problemas.push(`falta: ${clave}`)
    else if (typeof dic[clave] !== 'string' || !dic[clave].trim()) problemas.push(`vacía: ${clave}`)
    else if (huecos(dic[clave]) !== huecos(es[clave])) problemas.push(`huecos distintos en ${clave}: «${huecos(es[clave])}» frente a «${huecos(dic[clave])}»`)
  }
  for (const clave of Object.keys(dic)) if (!(clave in es)) problemas.push(`sobra: ${clave}`)
  console.log(`${fichero}: ${Object.keys(dic).length} claves, ${problemas.length} problemas`)
  problemas.slice(0, 25).forEach((p) => console.log('  - ' + p))
  fallos += problemas.length
}
console.log(`castellano: ${Object.keys(es).length} claves`)
process.exit(fallos ? 1 : 0)
