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


f = modulo.archivar_por_fecha


@publico
def test_basico():
    assert f(["in/informe_2026-03-15.csv", "in/notas.txt"]) == {
        "in/informe_2026-03-15.csv": "2026/03/informe_2026-03-15.csv",
        "in/notas.txt": "sin_fecha/notas.txt"}


@publico
def test_vacio():
    assert f([]) == {}


@publico
def test_otro_mes():
    assert f(["r_2025-12-01.pdf"]) == {"r_2025-12-01.pdf": "2025/12/r_2025-12-01.pdf"}


@oculto
def test_fecha_invalida():
    assert f(["r_2026-13-01.csv", "r_2026-02-30.csv"]) == {
        "r_2026-13-01.csv": "sin_fecha/r_2026-13-01.csv",
        "r_2026-02-30.csv": "sin_fecha/r_2026-02-30.csv"}


@oculto
def test_bisiesto():
    assert f(["r_2024-02-29.csv", "r_2025-02-29.csv"]) == {
        "r_2024-02-29.csv": "2024/02/r_2024-02-29.csv",
        "r_2025-02-29.csv": "sin_fecha/r_2025-02-29.csv"}


@oculto
def test_primera_aparicion():
    assert f(["r_2026-13-01_2026-03-01.csv", "r_2026-03-01_2026-04-02.csv"]) == {
        "r_2026-13-01_2026-03-01.csv": "sin_fecha/r_2026-13-01_2026-03-01.csv",
        "r_2026-03-01_2026-04-02.csv": "2026/03/r_2026-03-01_2026-04-02.csv"}


@oculto
def test_fecha_solo_en_nombre():
    assert f(["2026-03-01/notas.txt"]) == {"2026-03-01/notas.txt": "sin_fecha/notas.txt"}


@oculto
def test_ocultos_ignorados():
    assert f([".2026-03-01.csv", "x/.env", "a_2026-03-01.csv"]) == {
        "a_2026-03-01.csv": "2026/03/a_2026-03-01.csv"}


@oculto
def test_colision_basica():
    assert f(["a/r_2026-03-01.csv", "b/r_2026-03-01.csv", "c/r_2026-03-01.csv"]) == {
        "a/r_2026-03-01.csv": "2026/03/r_2026-03-01.csv",
        "b/r_2026-03-01.csv": "2026/03/r_2026-03-01_1.csv",
        "c/r_2026-03-01.csv": "2026/03/r_2026-03-01_2.csv"}


@oculto
def test_colision_con_sufijo_ocupado_y_sin_extension():
    assert f(["a/notas_1", "b/notas", "c/notas"]) == {
        "a/notas_1": "sin_fecha/notas_1", "b/notas": "sin_fecha/notas",
        "c/notas": "sin_fecha/notas_2"}


if __name__ == "__main__":
    print(json.dumps({
        "publicos_ok": _correr(PUBLICOS), "publicos_total": len(PUBLICOS),
        "ocultos_ok": _correr(OCULTOS), "ocultos_total": len(OCULTOS),
    }))

