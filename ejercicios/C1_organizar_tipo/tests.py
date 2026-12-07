import importlib, json, sys

modulo = importlib.import_module(sys.argv[1] if len(sys.argv) > 1 else "starter")
PUBLICOS, OCULTOS = [], []


def publico(fn):
    PUBLICOS.append(fn)
    return fn


def oculto(fn):
    OCULTOS.append(fn)
    return fn


def _correr(lista):
    ok = 0
    for t in lista:
        try:
            t()
            ok += 1
        except BaseException:
            pass
    return ok


f = modulo.organizar_por_tipo


@publico
def test_basico():
    assert f(["fotos/a.jpg", "docs/b.PDF", "c.csv"]) == {
        "fotos/a.jpg": "imagenes/a.jpg", "docs/b.PDF": "documentos/b.PDF", "c.csv": "datos/c.csv"}


@publico
def test_vacio():
    assert f([]) == {}


@publico
def test_otros():
    assert f(["x.zip"]) == {"x.zip": "otros/x.zip"}


@oculto
def test_extension_sin_mayusculas():
    assert f(["A.JPG", "B.Json"]) == {"A.JPG": "imagenes/A.JPG", "B.Json": "datos/B.Json"}


@oculto
def test_sin_extension():
    assert f(["src/Makefile"]) == {"src/Makefile": "otros/Makefile"}


@oculto
def test_ocultos_ignorados():
    assert f([".gitignore", "dir/.env", "a.txt"]) == {"a.txt": "documentos/a.txt"}


@oculto
def test_ultima_extension():
    assert f(["backup.tar.gz", "datos.final.csv"]) == {
        "backup.tar.gz": "otros/backup.tar.gz", "datos.final.csv": "datos/datos.final.csv"}


@oculto
def test_colision_basica():
    assert f(["a/foto.jpg", "b/foto.jpg", "c/foto.jpg"]) == {
        "a/foto.jpg": "imagenes/foto.jpg", "b/foto.jpg": "imagenes/foto_1.jpg",
        "c/foto.jpg": "imagenes/foto_2.jpg"}


@oculto
def test_colision_con_sufijo_ocupado():
    assert f(["a/foto_1.jpg", "b/foto.jpg", "c/foto.jpg"]) == {
        "a/foto_1.jpg": "imagenes/foto_1.jpg", "b/foto.jpg": "imagenes/foto.jpg",
        "c/foto.jpg": "imagenes/foto_2.jpg"}


@oculto
def test_colision_sin_extension():
    assert f(["a/Makefile", "b/Makefile"]) == {
        "a/Makefile": "otros/Makefile", "b/Makefile": "otros/Makefile_1"}


if __name__ == "__main__":
    print(json.dumps({
        "publicos_ok": _correr(PUBLICOS), "publicos_total": len(PUBLICOS),
        "ocultos_ok": _correr(OCULTOS), "ocultos_total": len(OCULTOS),
    }))

