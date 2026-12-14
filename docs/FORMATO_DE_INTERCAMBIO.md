# Formato de intercambio «edumind-quiz» (versión 1)

Fichero JSON en UTF-8 con el que EDUmind Quiz exporta e importa preguntas. Es abierto:
cualquiera puede generarlo o leerlo con otra herramienta.

Hay tres clases, indicadas en `kind`:

| `kind` | Qué contiene | Se puede importar |
|---|---|---|
| `bank` | Las preguntas aprobadas de una partida, sin equipos | Sí |
| `full` | Todo lo de una partida: propuestas con su historial, equipos y rondas | Sí (solo entran las aprobadas) |
| `account` | Todas las aulas y partidas de un docente | No |

**Ningún fichero incluye PIN ni contraseñas.**

## Banco (`bank`)

```json
{
  "format": "edumind-quiz",
  "version": 1,
  "kind": "bank",
  "exported_at": "2026-11-26T18:30:00+00:00",
  "game": {
    "name": "Repaso del trimestre",
    "num_options": 3,
    "min_questions": 5,
    "questions_per_round": 10,
    "seconds_per_question": 0,
    "archived": false,
    "created_at": "2026-11-20T09:00:00"
  },
  "areas": ["El cuerpo humano", "Alimentación"],
  "questions": [
    {
      "area": "El cuerpo humano",
      "text": "¿Cuántos huesos tiene un adulto?",
      "options": ["206", "106", "306"],
      "correct_option_index": 0,
      "explanation": "Al nacer son unos 300; algunos se sueldan al crecer."
    }
  ]
}
```

## Lo mínimo para importar

Para escribir un banco a mano o generarlo con otro programa basta con esto:

```json
{
  "format": "edumind-quiz",
  "version": 1,
  "questions": [
    { "area": "Alimentación", "text": "¿Cuántas comidas se recomiendan al día?",
      "options": ["Cinco", "Una", "Diez"], "correct_option_index": 0 }
  ]
}
```

| Campo | Regla |
|---|---|
| `format` | Siempre `"edumind-quiz"`. |
| `version` | Siempre `1`. |
| `questions` | De 1 a 500 preguntas. |
| `area` | Nombre del área, de 1 a 60 caracteres. Si no existe en la partida, se crea (máximo 12 áreas por partida). |
| `text` | Enunciado, de 3 a 500 caracteres. |
| `options` | De 2 a 6 respuestas distintas, cada una de 1 a 200 caracteres. |
| `correct_option_index` | Posición de la respuesta correcta **empezando en 0**. |
| `explanation` | Opcional, hasta 1000 caracteres. |
| `hint` | Opcional, hasta 300 caracteres. Pista del equipo autor para el comodín «Pista» (desde la 1.3.0; los ficheros anteriores no la llevan y siguen valiendo). |
| `status` | Opcional. Si está y no es `"validated"`, la pregunta no se importa. |

Los campos que no aparecen en esta tabla se ignoran.

## Qué pasa al importar

- Las preguntas entran **ya aprobadas** en la partida elegida.
- Se **saltan**, sin detener la importación: las que no tienen el mismo número de opciones
  que la partida, las que tienen respuestas repetidas o la correcta fuera de rango, y las
  que ya están en la misma área con el mismo enunciado. La app dice cuántas de cada.
- Si el fichero no cumple el formato, no se importa nada.

## Completa (`full`)

Añade a lo anterior:

- `teams`: `[{ "name": "Los Rayos" }]`.
- En cada pregunta: `status` (`pending`, `validated`, `returned`, `rejected`), `team`
  (nombre del equipo o `null` si era importada), `teacher_feedback` e `history` (lista de
  cambios de estado con `status`, `comment` y `timestamp`).
- `rounds`: `[{ "team", "started_at", "finished_at", "score", "total" }]`.

## Cuenta (`account`)

```json
{ "format": "edumind-quiz", "version": 1, "kind": "account", "exported_at": "…",
  "user": { "username": "maestra", "email": null },
  "classrooms": [ { "name": "6.º A", "games": [ { "kind": "full", "…": "…" } ] } ] }
```

## CSV

El banco también se descarga como CSV para hojas de cálculo: separado por punto y coma,
UTF-8 con marca inicial (BOM) y estas columnas: `area`, `pregunta`, `opcion_a`…,
`correcta` (letra) y `explicacion`. Las celdas que empiezan por `=`, `+`, `-` o `@` llevan
un apóstrofo delante para que la hoja de cálculo no las interprete como fórmulas. El CSV
es solo de salida: no se importa.

## Cambios de versión

Si el formato cambia de forma incompatible, `version` pasará a `2` y la app seguirá
leyendo la `1`.
