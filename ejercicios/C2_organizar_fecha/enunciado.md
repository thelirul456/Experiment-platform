# C2 · Archivar informes por fecha  (pareja C, ejercicio Y)

Los informes diarios llegan con la fecha en el nombre. Escribe un script que genere el **plan de movimientos** para archivarlos en carpetas por año y mes (no mueve nada, solo calcula el plan).

## Función a implementar
`archivar_por_fecha(rutas: list[str]) -> dict` en `starter.py`.
Recibe rutas como `"entrada/informe_2026-03-15.csv"` (separador `/`, todas distintas entre sí) y devuelve `{ruta_original: ruta_destino}`.

## Reglas
1. La fecha se busca **solo en el nombre del archivo** (no en los directorios): es la **primera** aparición del patrón `AAAA-MM-DD` (4-2-2 dígitos).
2. Si la fecha existe y es una **fecha real del calendario** (considera años bisiestos), el destino es `AAAA/MM/nombre_del_archivo`.
3. Si no hay patrón, o la **primera** aparición no es una fecha real (p. ej. `2026-13-01`, `2025-02-29`), el destino es `sin_fecha/nombre_del_archivo`.
4. Se conserva el nombre original completo (solo el nombre, sin los directorios de origen).
5. Los archivos **ocultos** (cuyo nombre empieza por `.`) se **ignoran**: no aparecen en el resultado.
6. **Colisiones:** si dos archivos terminan con el mismo destino, el primero (en el orden de entrada) conserva el nombre y los siguientes añaden `_1`, `_2`... **antes de la extensión** (`informe_1.csv`; sin extensión: `notas_1`). Se usa el primer sufijo que deje un destino libre.
7. Entrada vacía -> `{}`.

## Ejemplo
```python
archivar_por_fecha(["in/informe_2026-03-15.csv", "in/notas.txt"])
# {"in/informe_2026-03-15.csv": "2026/03/informe_2026-03-15.csv", "in/notas.txt": "sin_fecha/notas.txt"}
```
