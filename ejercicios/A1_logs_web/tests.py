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

f = modulo.resumen_errores


@publico
def test_basico():
    r = f(["2026-03-01 10:00:00 GET /api/users 200 100ms",
           "2026-03-01 10:00:01 GET /api/users 500 300ms",
           "2026-03-01 10:00:02 POST /api/login 200 50ms"])
    assert r == {"/api/users": {"total": 2, "errores": 1, "latencia_media": 200.0},
                 "/api/login": {"total": 1, "errores": 0, "latencia_media": 50.0}}


@publico
def test_vacio():
    assert f([]) == {}


@publico
def test_una_linea():
    r = f(["2026-03-01 10:00:00 GET /home 200 10ms"])
    assert r == {"/home": {"total": 1, "errores": 0, "latencia_media": 10.0}}


@oculto
def test_query_string():
    r = f(["2026-03-01 10:00:00 GET /api/users?id=3 200 10ms",
           "2026-03-01 10:00:01 GET /api/users?id=9 200 30ms"])
    assert r == {"/api/users": {"total": 2, "errores": 0, "latencia_media": 20.0}}


@oculto
def test_umbral_errores():
    r = f(["2026-03-01 10:00:00 GET /a 404 10ms",
           "2026-03-01 10:00:01 GET /a 499 10ms",
           "2026-03-01 10:00:02 GET /a 500 10ms",
           "2026-03-01 10:00:03 GET /a 503 10ms"])
    assert r["/a"]["errores"] == 2 and r["/a"]["total"] == 4


@oculto
def test_lineas_invalidas():
    r = f(["", "basura",
           "2026-03-01 10:00:00 GET /a 200",
           "2026-03-01 10:00:00 GET /a 200 abcms",
           "2026-03-01 10:00:00 GET /a 20 5ms",
           "2026-03-01 10:00:00 GET /a 200 5",
           "2026-03-01 10:00:00 GET /a 200 10ms"])
    assert r == {"/a": {"total": 1, "errores": 0, "latencia_media": 10.0}}


@oculto
def test_redondeo():
    r = f(["2026-03-01 10:00:00 GET /a 200 100ms",
           "2026-03-01 10:00:01 GET /a 200 101ms",
           "2026-03-01 10:00:02 GET /a 200 101ms"])
    assert r["/a"]["latencia_media"] == 100.7


@oculto
def test_solo_invalidas():
    assert f(["x", "y z"]) == {}


if __name__ == "__main__":
    print(json.dumps({
        "publicos_ok": _correr(PUBLICOS), "publicos_total": len(PUBLICOS),
        "ocultos_ok": _correr(OCULTOS), "ocultos_total": len(OCULTOS),
    }))

