# A2 · Resumen de fallos por microservicio  (pareja A, ejercicio Y)

Los microservicios de tu empresa escriben logs estructurados. Escribe un script que los resuma.

## Función a implementar
`resumen_fallos(lineas: list[str]) -> dict` en `starter.py`.

## Formato de línea
```
[FECHA_ISO] servicio=NOMBRE nivel=NIVEL duracion=MS
[2026-03-01T10:00:01] servicio=pagos nivel=ERROR duracion=300
```
Cuatro campos separados por espacios; los tres últimos son `clave=valor`, siempre en ese orden.

## Reglas
1. Agrupa por **servicio**.
2. Para cada servicio devuelve: `total` (nº de líneas), `errores` (líneas con nivel **ERROR o CRITICAL**) y `duracion_media` en ms, **redondeada a 1 decimal**.
3. Niveles válidos: `DEBUG, INFO, WARN, ERROR, CRITICAL`, **sin distinguir mayúsculas** (`error` = `ERROR`).
4. Una línea es **válida** solo si tiene 4 campos, el primero entre corchetes, las claves exactas y en orden, el servicio no vacío, el nivel válido y la duración un entero. Las inválidas se **ignoran** sin lanzar excepción.
5. Entrada vacía -> `{}`.

## Ejemplo
```python
resumen_fallos([
  "[2026-03-01T10:00:00] servicio=pagos nivel=INFO duracion=100",
  "[2026-03-01T10:00:01] servicio=pagos nivel=error duracion=300",
])
# {"pagos": {"total": 2, "errores": 1, "duracion_media": 200.0}}
```
