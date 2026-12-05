# Biblioteca de ilustraciones de las revistas (enlace a SharePoint)

Las ilustraciones de las revistas (fondos de las 8 preguntas, Asuntos Clave, Riesgos,
portadas) **no viven en el repositorio** (M35: el repo solo lleva código y reglas, nunca
material pesado ni datos). Viven en SharePoint, en la Base de Conocimiento del ecosistema:

**Ruta canónica (fuente de verdad):**
`Ecosistema Auditoría Externa / Base de Conocimiento / Biblioteca_Ilustraciones_Revistas`
- `catalogo.json` — índice: una entrada por imagen (`archivo`, `clave`, `tipo`,
  `uso_sugerido`, `origen`). 81 ilustraciones.
- `fondos/` — las imágenes (JPG/PNG).
- `LEEME_biblioteca.md` — clasificación (`tipo`: PREGUNTA · GEN · RIESGO · HOTEL · SECTOR)
  y cómo elegir la imagen por tema.

## Cómo la usa el generador / el flujo de auditoría externa
1. **Reutilizar, no regenerar:** antes de ilustrar una revista, consultar esta biblioteca
   y elegir la imagen que mejor sirva; generar una nueva solo si ninguna encaja.
2. Elegir **por tema** con `catalogo.json`: fondo por pregunta (`PREGUNTA`), y para cada
   Asunto Clave / Riesgo una `GEN`/`RIESGO` según el hallazgo (control interno → sala de
   control; tributario → calculadora; partes relacionadas → apretón de manos; riesgo alto
   → mar en tormenta, etc.). Las `SECTOR` (pesca/exportación) solo en clientes de ese rubro.
3. El número y el nivel de riesgo de cada tarjeta salen de la matriz del Excel (el motor
   `g_andamiaje`/las láminas), **no se inventan**. Los recuadros de narrativa los llena el
   flujo de auditoría externa (no este paquete).

> Para alimentar la biblioteca (agregar una imagen nueva y registrarla en `catalogo.json`),
> ver el `LEEME_biblioteca.md` en esa carpeta de SharePoint.
