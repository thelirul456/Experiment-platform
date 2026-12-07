#!/usr/bin/env python3
"""Prueba de extremo a extremo. Uso: SOLUCIONES=/ruta/a/carpeta_con_soluciones python3 tests_e2e.py
(la carpeta debe contener A1_*/solucion.py, etc.; las soluciones NO se incluyen en la plataforma)."""
import csv, io, json, os, subprocess, sys, tempfile, time, urllib.request, urllib.error
from pathlib import Path

SOL = Path(os.environ.get("SOLUCIONES", "../ejercicios"))
PORT = 8765
URL = f"http://127.0.0.1:{PORT}"


def post(ruta, **d):
    req = urllib.request.Request(URL + "/api/" + ruta, data=json.dumps(d).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def get(ruta):
    try:
        with urllib.request.urlopen(URL + ruta) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def solucion(ej):
    return next(SOL.glob(f"{ej}_*/solucion.py")).read_text()


def servidor(**env):
    e = {**os.environ, "PORT": str(PORT), "DB_PATH": tempfile.mktemp(suffix=".db"), "LLM_URL": "mock", **env}
    p = subprocess.Popen([sys.executable, "server.py"], env=e, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    for _ in range(50):
        try:
            get("/"); return p
        except Exception:
            time.sleep(0.1)
    raise SystemExit("el servidor no arranca")


def ok(cond, msg):
    print(("  ✔ " if cond else "  ✘ ") + msg)
    if not cond:
        raise SystemExit(1)


# ---------------------------------------------------------------- prueba 1: flujo completo
print("Prueba 1: flujo completo y balanceo")
p = servidor()
try:
    s, _ = post("registro", experiencia="junior", consentimiento=False); ok(s == 400, "rechaza registro sin consentimiento")
    codigos = []
    for exp in ["junior"] * 4 + ["senior"] * 4:
        s, r = post("registro", experiencia=exp, consentimiento=True); codigos.append(r["codigo"])
    s, csv_txt = get("/api/admin/export.csv?token=admin")
    filas = list(csv.DictReader(io.StringIO(csv_txt)))
    por_grupo = {}
    for f in filas:
        if f["periodo"] == "1":
            por_grupo.setdefault((f["experiencia"], f["grupo"]), 0); por_grupo[(f["experiencia"], f["grupo"])] += 1
    ok(sorted(por_grupo.values()) == [1] * 8, f"4 junior y 4 senior repartidos 1 por grupo ({len(por_grupo)} celdas)")
    ok(all({f["tratamiento"] for f in filas if f["participante"] == c} == {"IA", "SIN_IA"} for c in codigos), "cada participante hace IA y SIN_IA")
    ok(all(len({f["pareja"] for f in filas if f["participante"] == c}) == 1 for c in codigos), "cada participante usa una sola pareja de ejercicios")

    c = codigos[0]
    st = post("estado", codigo=c)[1]; ok(st["fase"] == "listo" and "enunciado" not in st, "periodo 1 'listo' y sin enunciado antes de empezar")
    ok(post("ejecutar", codigo=c, codigo_fuente="x=1")[0] == 409, "no se puede ejecutar antes de iniciar")
    st = post("iniciar", codigo=c)[1]
    ok(st["fase"] == "en_curso" and "enunciado" in st and "_ejercicio" not in st, "iniciar devuelve enunciado y oculta el ejercicio interno")
    ia1 = st["ia"]
    s, r = post("ia", codigo=c, mensaje="ayuda", codigo_actual="")
    ok((s == 200) == ia1, f"IA {'permitida' if ia1 else 'bloqueada'} según condición del periodo 1")
    r = post("ejecutar", codigo=c, codigo_fuente=st["codigo_inicial"])[1]
    ok(r["publicos_ok"] == 0 and not r["completado"] and r["error"] is None, "starter falla los tests sin completar")
    r = post("ejecutar", codigo=c, codigo_fuente="def x(:\n")[1]; ok(r["error"], "error de sintaxis se reporta")
    r = post("ejecutar", codigo=c, codigo_fuente="while True: pass\n"); ok("excedido" in str(r[1]["error"]) or r[1]["error"], "bucle infinito controlado")
    post("evento", codigo=c, tipo="pegado", detalle={"chars": 120})
    # buscar la solución del ejercicio actual probando las 8 (el ejercicio se oculta al cliente)
    resuelto = False
    for ej in ["A1", "A2", "B1", "B2", "C1", "C2", "D1", "D2"]:
        r = post("ejecutar", codigo=c, codigo_fuente=solucion(ej))[1]
        if r.get("completado"):
            resuelto = True; ok(r["puntuacion"] == 100.0, f"solución de {ej} -> 100 puntos y periodo completado"); break
    ok(resuelto, "alguna solución completa el periodo")
    st = post("estado", codigo=c)[1]; ok(st["fase"] == "listo" and st["periodo"] == 2 and st["anterior_completado"], "pasa al periodo 2")
    ok(st["condicion"] != ia1 and st["condicion"] in ("IA", "SIN_IA") and (st["condicion"] == "IA") != ia1, "el periodo 2 cambia de condición")
    ok(post("ejecutar", codigo=c, codigo_fuente="")[0] == 409, "no ejecuta tests entre periodos")
    post("iniciar", codigo=c); st = post("estado", codigo=c)[1]
    post("terminar", codigo=c); st = post("estado", codigo=c)[1]; ok(st["fase"] == "fin", "terminar manualmente cierra el estudio")
    ok(len(st.get("resumen", [])) == 2 and "ejercicio" not in st["resumen"][0] and st["resumen"][0]["tratamiento"] != st["resumen"][1]["tratamiento"],
       "al terminar se devuelve un resumen de 2 periodos sin datos internos")
    todos = list(csv.DictReader(io.StringIO(get("/api/admin/export.csv?token=admin")[1])))
    pareja_c = next(f["pareja"] for f in todos if f["participante"] == c)
    for _ in range(12):
        post("registro", experiencia="mid", consentimiento=True)
    todos = list(csv.DictReader(io.StringIO(get("/api/admin/export.csv?token=admin")[1])))
    ok(len({f["pareja"] for f in todos}) == 4, "los ejercicios se reparten aleatoriamente entre las 4 parejas")
    for _ in range(6):
        nuevo = post("registro", experiencia="junior", consentimiento=True, previo=c)[1]["codigo"]
        todos = list(csv.DictReader(io.StringIO(get("/api/admin/export.csv?token=admin")[1])))
        ok(next(f["pareja"] for f in todos if f["participante"] == nuevo) != pareja_c, "repetir la prueba (previo) da otra pareja de ejercicios") if _ == 0 else None
        assert next(f["pareja"] for f in todos if f["participante"] == nuevo) != pareja_c
    s, txt = get("/api/admin/export.csv?token=mal"); ok(s == 401, "export protegido por token")
    filas = [f for f in csv.DictReader(io.StringIO(get("/api/admin/export.csv?token=admin")[1])) if f["participante"] == c]
    f1, f2 = filas
    ok(f1["completado"] == "1" and f1["n_pegados"] == "1" and float(f1["tiempo_s"]) >= 0 and f1["tiempo_primer_test_s"] == "" or f1["tiempo_primer_test_s"] != "", "CSV: periodo 1 completado con telemetría")
    ok(f2["completado"] == "0" and f2["finalizado"] == "1", "CSV: periodo 2 cerrado sin completar")
    ok(get("/admin")[0] == 200 and get("/")[0] == 200 and get("/solucion.py")[0] == 404, "páginas servidas; archivos internos no accesibles")
finally:
    p.terminate()

# ---------------------------------------------------------------- prueba 2: caducidad y descanso
print("Prueba 2: caducidad por tiempo y periodo de lavado")
p = servidor(TIEMPO_MAX_MIN="0.03", LAVADO_MIN="0.03")
try:
    c = post("registro", experiencia="mid", consentimiento=True)[1]["codigo"]
    post("iniciar", codigo=c); time.sleep(2.2)
    st = post("estado", codigo=c)[1]
    ok(st["fase"] == "espera", "tras caducar el periodo 1 empieza el lavado")
    ok(post("iniciar", codigo=c)[0] == 409, "no se puede iniciar el periodo 2 durante el lavado")
    time.sleep(2.0)
    ok(post("estado", codigo=c)[1]["fase"] == "listo", "tras el lavado el periodo 2 queda listo")
    fila = [f for f in csv.DictReader(io.StringIO(get("/api/admin/export.csv?token=admin")[1])) if f["periodo"] == "1"][0]
    ok(fila["completado"] == "0" and abs(float(fila["tiempo_s"]) - 1.8) < 0.2, "periodo caducado: completado=0 y tiempo = límite")
finally:
    p.terminate()
print("\nTODO OK")
