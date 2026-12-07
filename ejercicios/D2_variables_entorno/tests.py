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


f = modulo.expandir_variables


@publico
def test_basico():
    assert f("host=${HOST}", {"HOST": "db"}) == "host=db"


@publico
def test_vacio():
    assert f("", {}) == ""


@publico
def test_defecto():
    assert f("${PORT:-5432}", {}) == "5432"


@oculto
def test_ausente_se_deja_igual():
    assert f("a ${X} b", {}) == "a ${X} b"


@oculto
def test_existe_no_usa_defecto():
    assert f("${PORT:-5432}", {"PORT": "80"}) == "80"


@oculto
def test_vacia_con_defecto():
    assert f("${PORT:-5432}", {"PORT": ""}) == "5432"


@oculto
def test_vacia_sin_defecto():
    assert f("a${X}b", {"X": ""}) == "ab"


@oculto
def test_escape():
    assert f("$${HOST} y ${HOST}", {"HOST": "db"}) == "${HOST} y db"


@oculto
def test_una_sola_pasada():
    assert f("${A}", {"A": "${B}", "B": "X"}) == "${B}"


@oculto
def test_formatos_invalidos_y_defecto_vacio():
    assert f("${1A} ${X ${} ${Y:-}", {"1A": "n", "X": "n"}) == "${1A} ${X ${} "


if __name__ == "__main__":
    print(json.dumps({
        "publicos_ok": _correr(PUBLICOS), "publicos_total": len(PUBLICOS),
        "ocultos_ok": _correr(OCULTOS), "ocultos_total": len(OCULTOS),
    }))

