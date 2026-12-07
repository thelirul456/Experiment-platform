# B2 · Consolidar movimientos de inventario  (pareja B, ejercicio Y)

Cada almacén exporta un CSV con sus movimientos de stock. Escribe un script que calcule el stock final por producto.

## Función a implementar
`consolidar_inventario(csv_textos: list[str]) -> dict` en `starter.py`. Cada elemento de la lista es el **contenido completo** de un CSV (texto).

## Formato
```
fecha,sku,movimiento,unidades
2026-03-01,ab-100,entrada,10
```
Cada CSV empieza con esa cabecera (que no es un dato).

## Reglas
1. Devuelve `{sku: stock_final}`, donde `entrada` suma y `salida` resta las unidades (el stock puede ser negativo).
2. El `sku` se **normaliza**: sin espacios al inicio/final y en mayúsculas (`" ab-100 "` = `"AB-100"`). El `movimiento` también se normaliza (sin espacios, minúsculas).
3. Una fila es **válida** solo si tiene 4 columnas, el movimiento es `entrada` o `salida` y `unidades` es un entero **> 0**. Las inválidas se **ignoran** sin lanzar excepción.
4. **Duplicados:** si la misma fila (misma fecha, sku normalizado, movimiento y unidades) aparece más de una vez, entre todos los CSV, **solo se cuenta una vez**.
5. Entrada vacía -> `{}`.

## Ejemplo
```python
consolidar_inventario(["fecha,sku,movimiento,unidades\n2026-03-01,ab-100,entrada,10\n2026-03-01,ab-100,salida,3"])
# {"AB-100": 7}
```
