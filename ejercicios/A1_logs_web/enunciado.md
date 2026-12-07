# A1 · Resumen de errores de un servidor web  (pareja A, ejercicio X)

Tu equipo recibe cada noche el log de acceso de un servidor web. Escribe un script que lo resuma.

## Función a implementar
`resumen_errores(lineas: list[str]) -> dict` en `starter.py`.

## Formato de línea
```
FECHA HORA METODO RUTA STATUS LATENCIAms
2026-03-01 10:00:01 GET /api/users 500 300ms
```
Seis campos separados por espacios.

## Reglas
1. Agrupa por **ruta**. Ignora la *query string* (`/api/users?id=3` cuenta como `/api/users`).
2. Para cada ruta devuelve: `total` (nº de peticiones), `errores` (peticiones con status **>= 500**) y `latencia_media` en ms, **redondeada a 1 decimal**.
3. Una línea es **válida** solo si tiene 6 campos, el status son 3 dígitos y la latencia es un entero seguido de `ms`. Las líneas inválidas se **ignoran** sin lanzar excepción.
4. Entrada vacía -> `{}`.

## Ejemplo
```python
resumen_errores([
  "2026-03-01 10:00:00 GET /api/users 200 100ms",
  "2026-03-01 10:00:01 GET /api/users 500 300ms",
])
# {"/api/users": {"total": 2, "errores": 1, "latencia_media": 200.0}}
```
