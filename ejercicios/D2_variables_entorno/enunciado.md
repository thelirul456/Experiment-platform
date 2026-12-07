# D2 · Expandir variables en archivos de configuración  (pareja D, ejercicio Y)

Tus archivos de configuración usan variables de entorno con valores por defecto. Escribe la función que las expande.

## Función a implementar
`expandir_variables(texto: str, entorno: dict) -> str` en `starter.py`. Los valores de `entorno` son siempre `str`.

## Reglas
1. Una **variable** tiene la forma `${NOMBRE}`. `NOMBRE` empieza por letra o `_` y continúa con letras, dígitos o `_`.
2. Forma con valor por defecto: `${NOMBRE:-defecto}`. El `defecto` es cualquier texto sin `}` (puede ser vacío).
3. Si la variable existe y **no está vacía**, se inserta su valor.
4. Si la variable existe pero está **vacía**: con `:-defecto` se usa el defecto; sin defecto se inserta cadena vacía.
5. Si la variable **no existe**: con `:-defecto` se usa el defecto; sin defecto, la variable se deja **tal cual**.
6. Se hace **una sola pasada**: si un valor insertado contiene `${OTRA}`, no se vuelve a expandir.
7. `$${` (dos signos `$`) es un **escape**: se convierte en `${` literal y el resto no se interpreta como variable (`$${HOST}` -> `${HOST}`).
8. Lo que no cumpla el formato (`${1A}`, `${X` sin cerrar, `${}`) se deja **tal cual**.

## Ejemplo
```python
expandir_variables("host=${HOST} port=${PORT:-5432} debug=${DEBUG}", {"HOST": "db"})
# "host=db port=5432 debug=${DEBUG}"
```
