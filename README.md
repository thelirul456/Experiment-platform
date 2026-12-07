# Plataforma del estudio AB/BA: programar con IA vs. sin IA

Servidor en Python (solo librería estándar, sin `pip install`) + una página web. Guarda todo en SQLite.

## Arrancar
**Con Docker:** edita `docker-compose.yml` (sobre todo `ADMIN_TOKEN` y la IA) y ejecuta `docker compose up --build`.
**Sin Docker, Windows** (PowerShell, Python 3.10+):
```
$env:ADMIN_TOKEN="secreto"; $env:LLM_URL="mock"; python server.py
```
(o doble clic en `iniciar.bat`).
**Sin Docker, Linux/macOS:** `ADMIN_TOKEN=secreto LLM_URL=mock python3 server.py`

Abre `http://localhost:8000`. Para ver las estadísticas, escribe **`000ADMIN`** en el campo «Código de participante»
(o abre `/admin`): pide el token `ADMIN_TOKEN` y muestra tablas, gráfica interactiva y descarga del CSV, sin ejercicios.
Para el laboratorio, los participantes entran con `http://IP-DEL-SERVIDOR:8000`.

## Flujo del participante
1. Se registra (nivel de experiencia + consentimiento) y recibe un código `P001`, `P002`… (con él puede retomar).
2. **Periodo 1** → pantalla con la condición (con/sin IA) → «Empezar» arranca el cronómetro (en el servidor).
3. Editor + enunciado + «Ejecutar tests». Con IA aparece además el chat. Termina cuando pasan **todos** los tests
   (públicos y ocultos), al agotar el tiempo o con «No puedo continuar».
4. **Periodo 2** con la otra condición y el otro ejercicio de la misma pareja.
5. **Resumen final** (tiempos, tests, puntuación, ejecuciones, consultas a la IA y comparación entre periodos) y botón
   «Volver a hacerla con otro usuario», que crea un participante nuevo con ejercicios de otra pareja.

## Qué hace el servidor
- **Aleatorización estratificada:** cada nuevo participante se asigna al grupo (1-4) con menos gente en su nivel de
  experiencia (empates al azar). La pareja de ejercicios (A-D) se elige al azar entre las menos usadas; quien repite la prueba recibe otra pareja distinta.
- Grupos: 1 = IA+X → SIN+Y · 2 = IA+Y → SIN+X · 3 = SIN+X → IA+Y · 4 = SIN+Y → IA+X (secuencia AB = IA primero).
- Todos los tiempos son del servidor. Los tests ocultos y las soluciones nunca llegan al navegador.
- **Telemetría:** ejecuciones (con el código de cada una), pegados, pérdidas de foco, prompts y respuestas de la IA.

## Exportar datos
Panel `000ADMIN` → «Descargar CSV» (formato largo, una fila por participante y periodo). Columnas:
`participante, grupo, secuencia, periodo, tratamiento, ejercicio, pareja, experiencia, finalizado, completado,
tiempo_s, tiempo_primer_test_s, n_ejecuciones, tests_ok, tests_total, puntuacion, n_prompts, n_pegados, n_perdidas_foco`.
`completado=0` con `finalizado=1` es un dato **censurado** (no terminó): trátalo con análisis de supervivencia.
Los intentos, eventos y prompts completos están en `data/estudio.db` (tablas `intentos`, `eventos`, `prompts_ia`).

## Configurar la IA
Cualquier servidor compatible con la API de chat de OpenAI: Ollama (local, sin coste), LM Studio, OpenAI, etc.
Variables `LLM_URL`, `LLM_MODEL`, `LLM_API_KEY`. El asistente recibe el enunciado y el código actual del participante.
Usa **el mismo modelo para todos** y regístralo en tu protocolo.

## Límites que debes conocer
- **En Windows sin Docker** el código de los participantes solo tiene límite de tiempo (15 s); no hay límite de memoria. Para el estudio real usa Docker o Linux.
- **«Sin IA» no se puede imponer técnicamente**: la página solo desactiva su chat. Para el estudio real haz las
  sesiones en un laboratorio supervisado y/o bloquea los dominios de IA en esos equipos.
- **Ejecución de código:** cada ejecución corre en un proceso aparte con límites de CPU, memoria y tiempo, dentro del
  contenedor (sin privilegios). Es razonable para un laboratorio universitario, no para internet abierto. Un
  participante malintencionado podría leer los tests del contenedor; para más aislamiento usa Piston/Judge0.
- El editor Monaco se carga desde un CDN (jsdelivr). Sin internet, la página usa un cuadro de texto simple.
- Cambia `ADMIN_TOKEN` y no expongas el puerto fuera de la red de la universidad.

## Prueba automática
`SOLUCIONES=/ruta/con/las/soluciones python3 tests_e2e.py` (simula participantes, grupos, tiempo, IA y CSV).

## Estructura
`server.py` (API + lógica) · `web/index.html` (participante) · `web/admin.html` · `ejercicios/*/` (enunciado, starter y
tests de cada ejercicio; sin soluciones) · `data/` (SQLite).
