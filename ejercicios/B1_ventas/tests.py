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

f = modulo.consolidar_ventas
H = "fecha,producto,cantidad,precio\n"


@publico
def test_basico():
    assert f([H + "2026-03-01,Cafe,2,3.50\n2026-03-01,Te,1,2.00"]) == {"cafe": 7.0, "te": 2.0}


@publico
def test_vacio():
    assert f([]) == {}


@publico
def test_dos_archivos():
    r = f([H + "2026-03-01,Cafe,2,3.50", H + "2026-03-02,Cafe,1,3.50"])
    assert r == {"cafe": 10.5}


@oculto
def test_normaliza_nombre():
    r = f([H + "2026-03-01, Cafe ,1,2.00\n2026-03-02,CAFE,1,2.00"])
    assert r == {"cafe": 4.0}


@oculto
def test_duplicados_entre_archivos():
    fila = "2026-03-01,Cafe,2,3.50"
    assert f([H + fila, H + fila]) == {"cafe": 7.0}


@oculto
def test_duplicado_normalizado():
    r = f([H + "2026-03-01,Cafe,2,3.50\n2026-03-01, cafe ,2,3.50"])
    assert r == {"cafe": 7.0}


@oculto
def test_filas_invalidas():
    r = f([H + "2026-03-01,Cafe,abc,3.50\n2026-03-01,Cafe,0,3.50\n"
               "2026-03-01,Cafe,-2,3.50\n2026-03-01,Cafe,1,-1\n"
               "2026-03-01,Cafe,1\n2026-03-01,Cafe,1,xx\n"
               "2026-03-01,Cafe,1,2.00"])
    assert r == {"cafe": 2.0}


@oculto
def test_redondeo_float():
    assert f([H + "2026-03-01,Pan,3,0.10"]) == {"pan": 0.3}


@oculto
def test_precio_cero_valido():
    assert f([H + "2026-03-01,Muestra,5,0"]) == {"muestra": 0.0}


if __name__ == "__main__":
    print(json.dumps({
        "publicos_ok": _correr(PUBLICOS), "publicos_total": len(PUBLICOS),
        "ocultos_ok": _correr(OCULTOS), "ocultos_total": len(OCULTOS),
    }))

