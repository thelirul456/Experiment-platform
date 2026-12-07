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


f = modulo.renderizar


@publico
def test_basico():
    assert f("Hola {{nombre}}", {"nombre": "Ana"}) == "Hola Ana"


@publico
def test_vacio():
    assert f("", {}) == ""


@publico
def test_anidado():
    assert f("{{usuario.nombre}}!", {"usuario": {"nombre": "Ana"}}) == "Ana!"


@oculto
def test_espacios_en_marcador():
    assert f("{{ nombre }} y {{  nombre}}", {"nombre": "Ana"}) == "Ana y Ana"


@oculto
def test_ausente_se_deja_igual():
    assert f("Hola {{x}} y {{ y }}", {}) == "Hola {{x}} y {{ y }}"


@oculto
def test_valores_no_texto():
    d = {"n": 3, "f": 1.5, "b": True, "c": 0, "v": "", "z": None, "k": False}
    assert f("{{n}}|{{f}}|{{b}}|{{c}}|{{v}}|{{z}}|{{k}}", d) == "3|1.5|True|0|||False"


@oculto
def test_dict_o_lista_se_dejan():
    d = {"usuario": {"nombre": "Ana"}, "l": [1, 2]}
    assert f("{{usuario}} {{l}}", d) == "{{usuario}} {{l}}"


@oculto
def test_una_sola_pasada():
    assert f("{{a}}", {"a": "{{b}}", "b": "X"}) == "{{b}}"


@oculto
def test_escape():
    assert f(r"\{{nombre}} y {{nombre}}", {"nombre": "Ana"}) == "{{nombre}} y Ana"


@oculto
def test_camino_por_no_diccionario():
    assert f("{{a.b}}", {"a": "texto"}) == "{{a.b}}"


if __name__ == "__main__":
    print(json.dumps({
        "publicos_ok": _correr(PUBLICOS), "publicos_total": len(PUBLICOS),
        "ocultos_ok": _correr(OCULTOS), "ocultos_total": len(OCULTOS),
    }))

