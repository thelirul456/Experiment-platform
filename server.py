#!/usr/bin/env python3
"""Plataforma del estudio cruzado AB/BA (con IA vs. sin IA). Solo librería estándar."""
import csv
import io
import json
import os
import random
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    import resource  # solo existe en Linux/macOS
except ImportError:
    resource = None

BASE = Path(__file__).parent
EJ_DIR = BASE / "ejercicios"
WEB_DIR = BASE / "web"
DB_PATH = os.environ.get("DB_PATH", str(BASE / "data" / "estudio.db"))
PORT = int(os.environ.get("PORT", "8000"))
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "admin")
TIEMPO_MAX_S = float(os.environ.get("TIEMPO_MAX_MIN", "30")) * 60
LAVADO_S = float(os.environ.get("LAVADO_MIN", "0")) * 60
LLM_URL = os.environ.get("LLM_URL", "")        # endpoint tipo OpenAI /v1/chat/completions ("mock" para pruebas)
LLM_MODEL = os.environ.get("LLM_MODEL", "")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "")

EXPERIENCIAS = ["junior", "mid", "senior"]
# grupo -> ((condicion periodo 1, indice ejercicio), (condicion periodo 2, indice ejercicio)); indice 0 = X, 1 = Y
GRUPOS = {
    1: (("IA", 0), ("SIN_IA", 1)),
    2: (("IA", 1), ("SIN_IA", 0)),
    3: (("SIN_IA", 0), ("IA", 1)),
    4: (("SIN_IA", 1), ("IA", 0)),
}
EJERCICIOS = {d.name.split("_")[0]: d for d in sorted(EJ_DIR.iterdir()) if d.is_dir()}
PAREJAS = [p for p in os.environ.get("PAREJAS", "A,B,C,D").split(",")
           if f"{p}1" in EJERCICIOS and f"{p}2" in EJERCICIOS]

LOCK = threading.Lock()
SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS participantes(
  codigo TEXT PRIMARY KEY, experiencia TEXT, pareja TEXT, grupo INTEGER, creado REAL, consentimiento REAL);
CREATE TABLE IF NOT EXISTS periodos(
  codigo TEXT, periodo INTEGER, condicion TEXT, ejercicio TEXT, inicio REAL, fin REAL, completado INTEGER,
  PRIMARY KEY(codigo, periodo));
CREATE TABLE IF NOT EXISTS intentos(
  id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT, periodo INTEGER, ts REAL, t_rel REAL,
  pub_ok INTEGER, pub_total INTEGER, ocu_ok INTEGER, ocu_total INTEGER, puntuacion REAL, error TEXT, fuente TEXT);
CREATE TABLE IF NOT EXISTS eventos(
  id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT, periodo INTEGER, ts REAL, t_rel REAL, tipo TEXT, detalle TEXT);
CREATE TABLE IF NOT EXISTS prompts_ia(
  id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT, periodo INTEGER, ts REAL, t_rel REAL, prompt TEXT, respuesta TEXT);
"""


class ApiError(Exception):
    def __init__(self, status, mensaje):
        super().__init__(mensaje)
        self.status, self.mensaje = status, mensaje


@contextmanager
def db():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=15)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init_db():
    with db() as c:
        c.executescript(SCHEMA)


# ------------------------------------------------------------------ registro y asignación
def registrar(body):
    exp = body.get("experiencia")
    if exp not in EXPERIENCIAS:
        raise ApiError(400, "Indica tu nivel de experiencia")
    if not body.get("consentimiento"):
        raise ApiError(400, "Es necesario aceptar el consentimiento informado")
    if not PAREJAS:
        raise ApiError(500, "No hay parejas de ejercicios disponibles")
    with LOCK, db() as c:
        n = c.execute("SELECT COUNT(*) FROM participantes").fetchone()[0] + 1
        while c.execute("SELECT 1 FROM participantes WHERE codigo=?", (f"P{n:03d}",)).fetchone():
            n += 1
        codigo = f"P{n:03d}"
        # aleatorización estratificada por experiencia: el grupo con menos gente en el estrato (empates al azar)
        cnt = {g: 0 for g in GRUPOS}
        for r in c.execute("SELECT grupo, COUNT(*) n FROM participantes WHERE experiencia=? GROUP BY grupo", (exp,)):
            cnt[r["grupo"]] = r["n"]
        grupo = random.choice([g for g, v in cnt.items() if v == min(cnt.values())])
        # la pareja de ejercicios se reparte de forma equilibrada
        pc = {p: 0 for p in PAREJAS}
        for r in c.execute("SELECT pareja, COUNT(*) n FROM participantes GROUP BY pareja"):
            if r["pareja"] in pc:
                pc[r["pareja"]] = r["n"]
        candidatas = list(PAREJAS)
        previo = c.execute("SELECT pareja FROM participantes WHERE codigo=?",
                           (str(body.get("previo", "")).upper(),)).fetchone()
        if previo and len(PAREJAS) > 1:  # quien repite la prueba recibe ejercicios distintos a los de antes
            candidatas = [p for p in PAREJAS if p != previo["pareja"]]
        minimo = min(pc[p] for p in candidatas)
        pareja = random.choice([p for p in candidatas if pc[p] == minimo])
        ahora = time.time()
        c.execute("INSERT INTO participantes VALUES(?,?,?,?,?,?)", (codigo, exp, pareja, grupo, ahora, ahora))
        for i, (cond, idx) in enumerate(GRUPOS[grupo], start=1):
            c.execute("INSERT INTO periodos(codigo,periodo,condicion,ejercicio) VALUES(?,?,?,?)",
                      (codigo, i, cond, f"{pareja}{idx + 1}"))
    return {"codigo": codigo}


# ------------------------------------------------------------------ estado
def cerrar(c, codigo, periodo, completado, fin):
    c.execute("UPDATE periodos SET fin=?, completado=? WHERE codigo=? AND periodo=? AND fin IS NULL",
              (fin, completado, codigo, periodo))


def periodos(c, codigo):
    return list(c.execute("SELECT * FROM periodos WHERE codigo=? ORDER BY periodo", (codigo,)))


def estado(c, codigo):
    p = c.execute("SELECT * FROM participantes WHERE codigo=?", (codigo,)).fetchone()
    if p is None:
        raise ApiError(404, "Código de participante no encontrado")
    ahora = time.time()
    for x in periodos(c, codigo):  # cierra por tiempo los periodos caducados
        if x["inicio"] is not None and x["fin"] is None and ahora - x["inicio"] > TIEMPO_MAX_S:
            cerrar(c, codigo, x["periodo"], 0, x["inicio"] + TIEMPO_MAX_S)
    per = periodos(c, codigo)
    base = {"codigo": codigo, "total_periodos": len(per), "tiempo_max_s": TIEMPO_MAX_S}
    actual = next((x for x in per if x["fin"] is None), None)
    if actual is None:
        campos = ["periodo", "tratamiento", "completado", "tiempo_s", "tiempo_primer_test_s", "n_ejecuciones",
                  "tests_ok", "tests_total", "puntuacion", "n_prompts"]
        return {**base, "fase": "fin", "resumen": [{k: f[k] for k in campos} for f in filas_export(c, codigo)]}
    info = {**base, "periodo": actual["periodo"], "condicion": actual["condicion"]}
    if actual["periodo"] > 1:
        info["anterior_completado"] = bool(per[actual["periodo"] - 2]["completado"])
    if actual["inicio"] is None:
        if actual["periodo"] > 1:
            espera = per[actual["periodo"] - 2]["fin"] + LAVADO_S - ahora
            if espera > 0:
                return {**info, "fase": "espera", "espera_s": espera}
        return {**info, "fase": "listo"}
    d = EJERCICIOS[actual["ejercicio"]]
    ult = c.execute("SELECT fuente FROM intentos WHERE codigo=? AND periodo=? ORDER BY id DESC LIMIT 1",
                    (codigo, actual["periodo"])).fetchone()
    return {**info, "fase": "en_curso", "ia": actual["condicion"] == "IA",
            "restante_s": max(0.0, TIEMPO_MAX_S - (ahora - actual["inicio"])),
            "enunciado": limpiar_enunciado((d / "enunciado.md").read_text(encoding="utf-8")),
            "codigo_inicial": ult["fuente"] if ult else (d / "starter.py").read_text(encoding="utf-8"),
            "_ejercicio": actual["ejercicio"], "_inicio": actual["inicio"]}


def limpiar_enunciado(txt):
    txt = re.sub(r"^# [A-Z]\d\s*·\s*", "# ", txt)
    txt = re.sub(r"\s*\(pareja [^)]*\)", "", txt, count=1)
    return txt.replace("`starter.py`", "el editor")


def limpiar_error(err):
    """Quita del traceback los marcos del arnés de tests y las rutas temporales."""
    out, saltar = [], False
    for linea in err.splitlines():
        if linea.lstrip().startswith("File ") and "tests.py" in linea:
            saltar = True
            continue
        if saltar and linea.startswith("    "):
            continue
        saltar = False
        out.append(linea.replace("participante.py", "tu_codigo.py"))
    txt = "\n".join(out).strip()
    if "has no attribute" in txt and "module 'participante'" in txt:
        return "Tu código debe definir la función indicada en el enunciado (revisa el nombre)."
    return txt[-600:] or "El programa no produjo resultados"


def publico(st):
    return {k: v for k, v in st.items() if not k.startswith("_")}


def pedir_estado(codigo):
    with db() as c:
        return estado(c, codigo)


def api_estado(b):
    return publico(pedir_estado(b.get("codigo", "")))


def api_iniciar(b):
    codigo = b.get("codigo", "")
    with LOCK, db() as c:
        st = estado(c, codigo)
        if st["fase"] != "listo":
            raise ApiError(409, "El periodo no se puede iniciar ahora")
        c.execute("UPDATE periodos SET inicio=? WHERE codigo=? AND periodo=? AND inicio IS NULL",
                  (time.time(), codigo, st["periodo"]))
        return publico(estado(c, codigo))


def api_terminar(b):
    codigo = b.get("codigo", "")
    with LOCK, db() as c:
        st = estado(c, codigo)
        if st["fase"] == "en_curso":
            cerrar(c, codigo, st["periodo"], 0, time.time())
        return publico(estado(c, codigo))


# ------------------------------------------------------------------ ejecución de tests
ENV_TESTS = ({"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
             if os.name == "posix" else
             {"PATH": os.environ.get("PATH", ""), "SYSTEMROOT": os.environ.get("SYSTEMROOT", r"C:\Windows"),
              "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"})


def _limites():
    if resource is None:
        return
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (512 * 2**20, 512 * 2**20))
    resource.setrlimit(resource.RLIMIT_FSIZE, (2**20, 2**20))
    os.setsid()


def ejecutar_tests(ejercicio, fuente):
    """Ejecuta tests.py contra el código del participante en un proceso aislado con límites."""
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "participante.py").write_text(fuente, encoding="utf-8")
        shutil.copy(EJERCICIOS[ejercicio] / "tests.py", tmp)
        try:
            r = subprocess.run([sys.executable, "-E", "-s", "tests.py", "participante"], cwd=tmp,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15,
                               preexec_fn=_limites if os.name == "posix" else None, env=ENV_TESTS)
        except subprocess.TimeoutExpired:
            return {"error": "Tiempo de ejecución excedido (¿bucle infinito?)"}
    lineas = [x for x in r.stdout.strip().splitlines() if x.strip()]
    try:
        return json.loads(lineas[-1])
    except (IndexError, ValueError):
        return {"error": limpiar_error(r.stderr)}


def api_ejecutar(b):
    codigo, fuente = b.get("codigo", ""), b.get("codigo_fuente", "")
    if not isinstance(fuente, str) or len(fuente) > 50_000:
        raise ApiError(400, "Código no válido")
    st = pedir_estado(codigo)
    if st["fase"] != "en_curso":
        raise ApiError(409, "No hay un periodo en curso")
    res = ejecutar_tests(st["_ejercicio"], fuente)
    ahora = time.time()
    t_rel = ahora - st["_inicio"]
    err = res.get("error")
    pub_ok, pub_t = res.get("publicos_ok", 0), res.get("publicos_total", 0)
    ocu_ok, ocu_t = res.get("ocultos_ok", 0), res.get("ocultos_total", 0)
    punt = 0.0 if err or not pub_t or not ocu_t else round(100 * (0.4 * pub_ok / pub_t + 0.6 * ocu_ok / ocu_t), 1)
    completado = bool(not err and pub_t and ocu_t and pub_ok == pub_t and ocu_ok == ocu_t)
    with LOCK, db() as c:
        if t_rel > TIEMPO_MAX_S:
            estado(c, codigo)  # cierra el periodo por tiempo
            return {"expirado": True}
        c.execute("INSERT INTO intentos(codigo,periodo,ts,t_rel,pub_ok,pub_total,ocu_ok,ocu_total,puntuacion,error,fuente)"
                  " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                  (codigo, st["periodo"], ahora, t_rel, pub_ok, pub_t, ocu_ok, ocu_t, punt, err, fuente))
        if completado:
            cerrar(c, codigo, st["periodo"], 1, ahora)
    return {"publicos_ok": pub_ok, "publicos_total": pub_t, "ocultos_ok": ocu_ok, "ocultos_total": ocu_t,
            "puntuacion": punt, "completado": completado, "error": err}


# ------------------------------------------------------------------ telemetría e IA
def api_evento(b):
    st = pedir_estado(b.get("codigo", ""))
    if st["fase"] != "en_curso":
        return {"ok": False}
    ahora = time.time()
    with db() as c:
        c.execute("INSERT INTO eventos(codigo,periodo,ts,t_rel,tipo,detalle) VALUES(?,?,?,?,?,?)",
                  (b["codigo"], st["periodo"], ahora, ahora - st["_inicio"], str(b.get("tipo", ""))[:40],
                   json.dumps(b.get("detalle", {}))[:500]))
    return {"ok": True}


def llamar_llm(mensajes):
    if LLM_URL == "mock":
        return "(Respuesta simulada de la IA.)\n```python\ndef ejemplo():\n    pass\n```"
    if not LLM_URL:
        return "La IA no está configurada en el servidor (variable LLM_URL)."
    cab = {"Content-Type": "application/json"}
    if LLM_API_KEY:
        cab["Authorization"] = "Bearer " + LLM_API_KEY
    req = urllib.request.Request(
        LLM_URL, headers=cab,
        data=json.dumps({"model": LLM_MODEL, "messages": mensajes, "temperature": 0.2}).encode())
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.load(r)["choices"][0]["message"]["content"]
    except Exception as e:  # noqa: BLE001
        return f"Error al consultar la IA: {e}"


def api_ia(b):
    codigo = b.get("codigo", "")
    mensaje = str(b.get("mensaje", ""))[:4000].strip()
    actual = str(b.get("codigo_actual", ""))[:20_000]
    st = pedir_estado(codigo)
    if st["fase"] != "en_curso" or not st["ia"]:
        raise ApiError(403, "La IA no está disponible en este periodo")
    if not mensaje:
        raise ApiError(400, "Mensaje vacío")
    with db() as c:
        hist = list(c.execute("SELECT prompt, respuesta FROM prompts_ia WHERE codigo=? AND periodo=? "
                              "ORDER BY id DESC LIMIT 8", (codigo, st["periodo"])))[::-1]
    msgs = [{"role": "system", "content":
             "Eres un asistente de programación que ayuda a resolver ejercicios de automatización con scripts "
             "en Python. Responde en español y de forma concisa.\n\nEnunciado del ejercicio:\n" + st["enunciado"]}]
    for h in hist:
        msgs += [{"role": "user", "content": h["prompt"]}, {"role": "assistant", "content": h["respuesta"]}]
    msgs.append({"role": "user", "content": mensaje + "\n\nMi código actual:\n```python\n" + actual + "\n```"})
    respuesta = llamar_llm(msgs)
    ahora = time.time()
    with db() as c:
        c.execute("INSERT INTO prompts_ia(codigo,periodo,ts,t_rel,prompt,respuesta) VALUES(?,?,?,?,?,?)",
                  (codigo, st["periodo"], ahora, ahora - st["_inicio"], mensaje, respuesta))
    return {"respuesta": respuesta}


# ------------------------------------------------------------------ administración y exportación
COLUMNAS = ["participante", "grupo", "secuencia", "periodo", "tratamiento", "ejercicio", "pareja", "experiencia",
            "finalizado", "completado", "tiempo_s", "tiempo_primer_test_s", "n_ejecuciones", "tests_ok",
            "tests_total", "puntuacion", "n_prompts", "n_pegados", "n_perdidas_foco"]


def filas_export(c, codigo=None):
    filas = []
    q = ("SELECT p.*, q.experiencia, q.pareja, q.grupo FROM periodos p JOIN participantes q USING(codigo) "
         + ("WHERE p.codigo=? " if codigo else "") + "ORDER BY p.codigo, p.periodo")
    for p in c.execute(q, (codigo,) if codigo else ()).fetchall():
        k = (p["codigo"], p["periodo"])
        ints = c.execute("SELECT * FROM intentos WHERE codigo=? AND periodo=?", k).fetchall()
        mejor = max(ints, key=lambda r: (r["pub_ok"] + r["ocu_ok"], r["puntuacion"]), default=None)
        con_ok = [r["t_rel"] for r in ints if r["pub_ok"] + r["ocu_ok"] > 0]
        ev = dict(c.execute("SELECT tipo, COUNT(*) FROM eventos WHERE codigo=? AND periodo=? GROUP BY tipo", k).fetchall())
        n_pr = c.execute("SELECT COUNT(*) FROM prompts_ia WHERE codigo=? AND periodo=?", k).fetchone()[0]
        fin = p["fin"] is not None
        filas.append({
            "participante": p["codigo"], "grupo": p["grupo"], "secuencia": "AB" if p["grupo"] in (1, 2) else "BA",
            "periodo": p["periodo"], "tratamiento": p["condicion"], "ejercicio": p["ejercicio"],
            "pareja": p["pareja"], "experiencia": p["experiencia"], "finalizado": int(fin),
            "completado": p["completado"] if fin else "",
            "tiempo_s": round(p["fin"] - p["inicio"], 1) if fin and p["inicio"] else "",
            "tiempo_primer_test_s": round(min(con_ok), 1) if con_ok else "",
            "n_ejecuciones": len(ints), "tests_ok": (mejor["pub_ok"] + mejor["ocu_ok"]) if mejor else 0,
            "tests_total": (mejor["pub_total"] + mejor["ocu_total"]) if mejor else "",
            "puntuacion": max((r["puntuacion"] for r in ints), default=0),
            "n_prompts": n_pr, "n_pegados": ev.get("pegado", 0), "n_perdidas_foco": ev.get("foco_perdido", 0)})
    return filas


def comprobar_admin(q):
    if q.get("token", [""])[0] != ADMIN_TOKEN:
        raise ApiError(401, "Token de administrador incorrecto")


def admin_resumen(q):
    comprobar_admin(q)
    with db() as c:
        grupos = {str(r["grupo"]) + "/" + r["experiencia"]: r["n"] for r in c.execute(
            "SELECT grupo, experiencia, COUNT(*) n FROM participantes GROUP BY grupo, experiencia")}
        return {"participantes": c.execute("SELECT COUNT(*) FROM participantes").fetchone()[0],
                "por_grupo_experiencia": grupos, "columnas": COLUMNAS, "filas": filas_export(c)}


def admin_csv(q):
    comprobar_admin(q)
    with db() as c:
        filas = filas_export(c)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNAS)
    w.writeheader()
    w.writerows(filas)
    return buf.getvalue()


# ------------------------------------------------------------------ servidor HTTP
POST = {"/api/registro": registrar, "/api/estado": api_estado, "/api/iniciar": api_iniciar,
        "/api/terminar": api_terminar, "/api/ejecutar": api_ejecutar, "/api/evento": api_evento, "/api/ia": api_ia}
PAGINAS = {"/": "index.html", "/index.html": "index.html", "/admin": "index.html"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _enviar(self, status, cuerpo, tipo, extra=None):
        datos = cuerpo.encode("utf-8") if isinstance(cuerpo, str) else cuerpo
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(datos)

    def _json(self, status, obj):
        self._enviar(status, json.dumps(obj, ensure_ascii=False), "application/json; charset=utf-8")

    def _manejar(self, fn):
        try:
            fn()
        except ApiError as e:
            self._json(e.status, {"error": e.mensaje})
        except Exception as e:  # noqa: BLE001
            print("ERROR", repr(e), file=sys.stderr)
            self._json(500, {"error": "Error interno del servidor"})

    def do_GET(self):
        def f():
            from urllib.parse import parse_qs, urlparse
            u = urlparse(self.path)
            if u.path in PAGINAS:
                return self._enviar(200, (WEB_DIR / PAGINAS[u.path]).read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/admin/resumen":
                return self._json(200, admin_resumen(parse_qs(u.query)))
            if u.path == "/api/admin/export.csv":
                return self._enviar(200, admin_csv(parse_qs(u.query)), "text/csv; charset=utf-8",
                                    {"Content-Disposition": 'attachment; filename="resultados_estudio.csv"'})
            raise ApiError(404, "No encontrado")
        self._manejar(f)

    def do_POST(self):
        def f():
            fn = POST.get(self.path)
            if fn is None:
                raise ApiError(404, "No encontrado")
            n = int(self.headers.get("Content-Length", 0))
            if n > 200_000:
                raise ApiError(413, "Petición demasiado grande")
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                raise ApiError(400, "JSON no válido")
            self._json(200, fn(body))
        self._manejar(f)


if __name__ == "__main__":
    init_db()
    print(f"Plataforma en http://0.0.0.0:{PORT}  |  parejas: {PAREJAS}  |  tiempo máx: {TIEMPO_MAX_S / 60:g} min"
          f"  |  IA: {'sí' if LLM_URL else 'no configurada'}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
