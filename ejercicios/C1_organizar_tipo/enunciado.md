# C1 · Organizar descargas por tipo de archivo  (pareja C, ejercicio X)

Tu carpeta de descargas es un caos. Escribe un script que genere el **plan de movimientos** para ordenarla por tipo de archivo (no mueve nada, solo calcula el plan).

## Función a implementar
`organizar_por_tipo(rutas: list[str]) -> dict` en `starter.py`.
Recibe rutas como `"fotos/a.jpg"` (separador `/`, todas distintas entre sí) y devuelve `{ruta_original: ruta_destino}`.

## Reglas
1. La carpeta destino depende de la **extensión** (lo que hay tras el último `.` del nombre del archivo), sin distinguir mayúsculas:
   - `imagenes`: jpg, jpeg, png, gif
   - `documentos`: pdf, doc, docx, txt
   - `datos`: csv, json, xlsx
   - `otros`: cualquier otra extensión y los archivos **sin extensión**
2. El destino es `carpeta/nombre_del_archivo` (solo el nombre, sin los directorios de origen; se **conserva** el nombre original, incluidas las mayúsculas).
3. Los archivos **ocultos** (cuyo nombre empieza por `.`) se **ignoran**: no aparecen en el resultado.
4. **Colisiones:** si dos archivos terminan con el mismo destino, el primero (en el orden de entrada) conserva el nombre y los siguientes añaden `_1`, `_2`... **antes de la extensión** (`foto_1.jpg`; sin extensión: `Makefile_1`). Se usa el primer sufijo que deje un destino libre.
5. Entrada vacía -> `{}`.

## Ejemplo
```python
organizar_por_tipo(["fotos/a.jpg", "docs/b.PDF", "c.csv"])
# {"fotos/a.jpg": "imagenes/a.jpg", "docs/b.PDF": "documentos/b.PDF", "c.csv": "datos/c.csv"}
```
