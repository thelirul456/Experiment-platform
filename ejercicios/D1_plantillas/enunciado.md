# D1 · Generador de correos desde plantillas  (pareja D, ejercicio X)

Tu equipo envía correos automáticos a partir de plantillas con marcadores. Escribe la función que los rellena.

## Función a implementar
`renderizar(plantilla: str, datos: dict) -> str` en `starter.py`.

## Reglas
1. Un **marcador** tiene la forma `{{ruta}}`, con espacios opcionales dentro de las llaves (`{{ ruta }}`). La `ruta` son letras, dígitos, `_` y `.`.
2. La `ruta` navega por diccionarios anidados separando con `.`: `{{usuario.nombre}}` lee `datos["usuario"]["nombre"]`.
3. El valor se inserta convertido a texto con `str()`. Si el valor es `None`, se inserta una cadena vacía. Ojo: `0`, `False` y `""` son valores válidos y se insertan.
4. Si la ruta **no existe** (clave ausente o el camino pasa por algo que no es un diccionario), el marcador se deja **tal cual**, con sus espacios.
5. Si la ruta apunta a un **diccionario o lista**, el marcador también se deja tal cual.
6. Se hace **una sola pasada**: si un valor insertado contiene `{{algo}}`, no se vuelve a sustituir.
7. `\{{` (barra invertida + dos llaves) es un **escape**: se convierte en `{{` literal y el resto no se interpreta como marcador (`\{{nombre}}` -> `{{nombre}}`).

## Ejemplo
```python
renderizar("Hola {{ usuario.nombre }}, tienes {{n}} avisos {{x}}", {"usuario": {"nombre": "Ana"}, "n": 3})
# "Hola Ana, tienes 3 avisos {{x}}"
```
