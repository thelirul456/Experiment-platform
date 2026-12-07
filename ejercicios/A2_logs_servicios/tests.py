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

f = modulo.resumen_fallos


def L(s, n, d):
    return f"[2026-03-01T10:00:00] servicio={s} nivel={n} duracion={d}"


@publico
def test_basico():
    r = f([L("pagos", "INFO", 100), L("pagos", "ERROR", 300), L("auth", "INFO", 50)])
    assert r == {"pagos": {"total": 2, "errores": 1, "duracion_media": 200.0},
                 "auth": {"total": 1, "errores": 0, "duracion_media": 50.0}}


@publico
def test_vacio():
    assert f([]) == {}


@publico
def test_una_linea():
    assert f([L("a", "INFO", 10)]) == {"a": {"total": 1, "errores": 0, "duracion_media": 10.0}}


@oculto
def test_nivel_sin_mayusculas():
    r = f([L("a", "error", 10), L("a", "Critical", 10), L("a", "warn", 10)])
    assert r["a"]["errores"] == 2 and r["a"]["total"] == 3


@oculto
def test_niveles_que_no_son_error():
    r = f([L("a", "DEBUG", 1), L("a", "INFO", 1), L("a", "WARN", 1)])
    assert r["a"]["errores"] == 0


@oculto
def test_lineas_invalidas():
    r = f(["", "basura",
           "[2026-03-01T10:00:00] servicio=a nivel=INFO",
           "[2026-03-01T10:00:00] servicio=a nivel=FATAL duracion=5",
           "[2026-03-01T10:00:00] servicio=a nivel=INFO duracion=abc",
           "[2026-03-01T10:00:00] servicio= nivel=INFO duracion=5",
           "2026-03-01T10:00:00 servicio=a nivel=INFO duracion=5",
           "[2026-03-01T10:00:00] nivel=INFO servicio=a duracion=5",
           L("a", "INFO", 10)])
    assert r == {"a": {"total": 1, "errores": 0, "duracion_media": 10.0}}


@oculto
def test_redondeo():
    r = f([L("a", "INFO", 100), L("a", "INFO", 101), L("a", "INFO", 101)])
    assert r["a"]["duracion_media"] == 100.7


@oculto
def test_solo_invalidas():
    assert f(["x", "y z"]) == {}


if __name__ == "__main__":
    print(json.dumps({
        "publicos_ok": _correr(PUBLICOS), "publicos_total": len(PUBLICOS),
        "ocultos_ok": _correr(OCULTOS), "ocultos_total": len(OCULTOS),
    }))

