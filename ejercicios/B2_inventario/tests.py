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

f = modulo.consolidar_inventario
H = "fecha,sku,movimiento,unidades\n"


@publico
def test_basico():
    assert f([H + "2026-03-01,ab-100,entrada,10\n2026-03-01,ab-100,salida,3"]) == {"AB-100": 7}


@publico
def test_vacio():
    assert f([]) == {}


@publico
def test_dos_archivos():
    r = f([H + "2026-03-01,x1,entrada,5", H + "2026-03-02,x1,entrada,2"])
    assert r == {"X1": 7}


@oculto
def test_normaliza_sku_y_movimiento():
    r = f([H + "2026-03-01, ab-1 ,Entrada,4\n2026-03-02,AB-1, SALIDA ,1"])
    assert r == {"AB-1": 3}


@oculto
def test_duplicados_entre_archivos():
    fila = "2026-03-01,x1,entrada,5"
    assert f([H + fila, H + fila]) == {"X1": 5}


@oculto
def test_duplicado_normalizado():
    r = f([H + "2026-03-01,x1,entrada,5\n2026-03-01, X1 ,entrada,5"])
    assert r == {"X1": 5}


@oculto
def test_stock_negativo():
    assert f([H + "2026-03-01,x1,salida,4"]) == {"X1": -4}


@oculto
def test_filas_invalidas():
    r = f([H + "2026-03-01,x1,devolucion,3\n2026-03-01,x1,entrada,abc\n"
               "2026-03-01,x1,entrada,0\n2026-03-01,x1,entrada,-2\n"
               "2026-03-01,x1,entrada\n2026-03-01,x1,entrada,6"])
    assert r == {"X1": 6}


@oculto
def test_stock_cero_se_conserva():
    r = f([H + "2026-03-01,x1,entrada,5\n2026-03-02,x1,salida,5"])
    assert r == {"X1": 0}


if __name__ == "__main__":
    print(json.dumps({
        "publicos_ok": _correr(PUBLICOS), "publicos_total": len(PUBLICOS),
        "ocultos_ok": _correr(OCULTOS), "ocultos_total": len(OCULTOS),
    }))

