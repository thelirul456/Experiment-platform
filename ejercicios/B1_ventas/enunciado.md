# B1 · Consolidar ventas de varias tiendas  (pareja B, ejercicio X)

Cada tienda exporta un CSV de ventas. Escribe un script que los consolide en un único resumen de ingresos por producto.

## Función a implementar
`consolidar_ventas(csv_textos: list[str]) -> dict` en `starter.py`. Cada elemento de la lista es el **contenido completo** de un CSV (texto).

## Formato
```
fecha,producto,cantidad,precio
2026-03-01,Cafe,2,3.50
```
Cada CSV empieza con esa cabecera (que no es un dato).

## Reglas
1. Devuelve `{producto: ingresos_totales}`, con ingresos = suma de `cantidad * precio`, **redondeados a 2 decimales**.
2. El nombre del producto se **normaliza**: sin espacios al inicio/final y en minúsculas (`" Cafe "` = `"cafe"`).
3. Una fila es **válida** solo si tiene 4 columnas, `cantidad` es un entero **> 0** y `precio` es un número **>= 0**. Las inválidas se **ignoran** sin lanzar excepción.
4. **Duplicados:** si la misma fila (misma fecha, producto normalizado, cantidad y precio) aparece más de una vez, entre todos los CSV, **solo se cuenta una vez**.
5. Entrada vacía -> `{}`.

## Ejemplo
```python
consolidar_ventas(["fecha,producto,cantidad,precio\n2026-03-01,Cafe,2,3.50\n2026-03-01,Te,1,2.00"])
# {"cafe": 7.0, "te": 2.0}
```
