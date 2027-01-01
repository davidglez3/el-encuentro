"""Bot de ofertas: lee Telegram, actualiza ofertas.json y cervezas.json, y responde.

recoger   lee los mensajes pendientes y escribe los dos archivos
confirmar responde y marca los mensajes como leídos (después del push)
"""
import json, os, re, sys, urllib.error, urllib.request
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

OFERTAS = Path(__file__).resolve().parent.parent / "ofertas.json"
CERVEZAS = OFERTAS.with_name("cervezas.json")
PENDIENTE = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "pendiente.json"
TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
ADMINS = set(re.findall(r"\d+", os.environ.get("TELEGRAM_ADMINS", "")))
AYUDA = """Comandos:
/oferta Nombre | descripción | precio
/oferta Nombre | descripción | precio | 15/01 (último día)
/lista (ofertas con su número)
/precio número precio
/editar número | nombre | descripción | precio | fecha
   (deja vacío lo que no cambie; en fecha, "no" la quita)
/borrar número
/cervezas (grifos con su número)
/cerveza número precio
Ejemplo: /oferta Jarra y nachos | Jarra de litro con nachos | 10 € | 15/01"""


def api(metodo, **datos):
    req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{metodo}",
                                 json.dumps(datos).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["result"]


def leer_fecha(t, hoy):
    """Acepta 15/01 o 15/01/2027. Sin año, usa la próxima vez que caiga ese día."""
    m = re.fullmatch(r"(?:hasta\s+)?(?:el\s+)?(\d{1,2})/(\d{1,2})(?:/(\d{4}))?", t.strip(), re.I)
    if not m:
        raise ValueError
    d, mes, a = int(m[1]), int(m[2]), m[3]
    f = date(int(a) if a else hoy.year, mes, d)
    if f < hoy:
        if a:
            raise ValueError
        f = date(hoy.year + 1, mes, d)
    return f.isoformat()


def poner_euro(p):
    return p + " €" if re.fullmatch(r"[\d.,]+", p) else p


def buscar(lista, n):
    return next((x for x in lista if str(x["id"]) == n.strip().lstrip("#")), None)


def largo(nombre, texto, precio):
    return len(nombre) > 40 or len(texto) > 140 or len(precio) > 12


LARGO = "Demasiado largo: nombre hasta 40 letras, descripción hasta 140 y precio hasta 12."
FECHA = "No entiendo la fecha o ya ha pasado. Escríbela así: 15/01"


def atender(texto, ofertas, cervezas, uid, hoy):
    """Cambia ofertas o cervezas y devuelve la respuesta."""
    cmd, _, resto = texto.strip().partition(" ")
    cmd = cmd.split("@")[0].lower()
    if cmd == "/oferta":
        p = [x.strip() for x in resto.split("|")]
        if len(p) not in (3, 4) or not all(p[:3]):
            return "Me falta algún dato.\n\n" + AYUDA
        if largo(*p[:3]):
            return LARGO
        try:
            hasta = leer_fecha(p[3], hoy) if len(p) == 4 and p[3] else None
        except ValueError:
            return FECHA
        if not any(o.get("msg") == uid for o in ofertas):  # no duplicar si se reintenta
            ofertas.insert(0, {"id": max((o["id"] for o in ofertas), default=0) + 1, "nombre": p[0],
                               "texto": p[1], "precio": poner_euro(p[2]), "hasta": hasta, "msg": uid})
        return f"Guardada: {p[0]}. Saldrá en la web en unos minutos."
    if cmd in ("/precio", "/cerveza"):
        n, _, precio = resto.strip().partition(" ")
        precio = precio.strip()
        x = buscar(ofertas if cmd == "/precio" else cervezas, n)
        if not x:
            return "No encuentro ese número. Mira " + ("/lista" if cmd == "/precio" else "/cervezas")
        if not re.search(r"\d", precio) or len(precio) > 12:
            return f"Escribe el precio detrás del número: {cmd} {n} 3,50"
        x["precio"] = poner_euro(precio)
        return f"Cambiado: {x['nombre']}, {x['precio']}. Saldrá en la web en unos minutos."
    if cmd == "/editar":
        p = [x.strip() for x in resto.split("|")]
        o = buscar(ofertas, p[0])
        if not o:
            return "No encuentro ese número. Mira /lista"
        if len(p) > 5 or not any(p[1:]):
            return "Me falta qué cambiar.\n\n" + AYUDA
        p += [""] * (5 - len(p))
        if largo(*p[1:4]):
            return LARGO
        try:
            hasta = o.get("hasta") if not p[4] else None if p[4].lower() == "no" else leer_fecha(p[4], hoy)
        except ValueError:
            return FECHA
        o.update(nombre=p[1] or o["nombre"], texto=p[2] or o["texto"],
                 precio=poner_euro(p[3]) if p[3] else o["precio"], hasta=hasta)
        return f"Cambiada: {o['nombre']}, {o['precio']}. Saldrá en la web en unos minutos."
    if cmd == "/cervezas":
        return "\n".join(f"{c['id']}. {c['nombre']}, {c['precio']}" for c in cervezas)
    if cmd == "/borrar":
        o = buscar(ofertas, resto)
        if not o:
            return "No encuentro ese número. Mira /lista"
        ofertas.remove(o)
        return f"Borrada: {o['nombre']}."
    if cmd == "/lista":
        return "\n".join(f"{o['id']}. {o['nombre']}, {o['precio']}" + (
            f" (hasta {o['hasta'][8:]}/{o['hasta'][5:7]})" if o.get("hasta") else "") for o in ofertas) or "No hay ofertas."
    return AYUDA


def guardar(ruta, lista, antes):
    if lista != antes:
        ruta.write_text("[\n" + ",\n".join("  " + json.dumps(x, ensure_ascii=False) for x in lista) + "\n]\n", "utf-8")


def recoger():
    PENDIENTE.unlink(missing_ok=True)
    if not TOKEN:
        return print("Falta TELEGRAM_TOKEN: bot sin configurar.")
    nuevos = api("getUpdates", allowed_updates=["message"])
    if not nuevos:
        return print("Sin mensajes.")
    hoy = datetime.now(ZoneInfo("Europe/Madrid")).date()
    antes, antes_c = (json.loads(r.read_text("utf-8")) for r in (OFERTAS, CERVEZAS))
    cervezas = [dict(c) for c in antes_c]
    ofertas = [dict(o) for o in antes if not o.get("hasta") or o["hasta"] >= hoy.isoformat()]
    respuestas = []
    for u in nuevos:
        m = u.get("message") or {}
        quien, texto = str(m.get("from", {}).get("id", "")), m.get("text", "")
        if not texto:
            continue
        if texto.split()[0].split("@")[0] == "/id":
            r = f"Tu número es {quien}"
        elif quien in ADMINS:
            r = atender(texto, ofertas, cervezas, u["update_id"], hoy)
        else:
            continue  # los desconocidos no reciben respuesta
        respuestas.append([m["chat"]["id"], r])
    guardar(OFERTAS, ofertas, antes)
    guardar(CERVEZAS, cervezas, antes_c)
    PENDIENTE.write_text(json.dumps({"offset": nuevos[-1]["update_id"] + 1, "respuestas": respuestas}), "utf-8")
    print(len(nuevos), "mensajes leídos.")


def confirmar():
    if not PENDIENTE.exists():
        return
    p = json.loads(PENDIENTE.read_text("utf-8"))
    api("getUpdates", offset=p["offset"], limit=1, allowed_updates=["message"])
    for chat, r in p["respuestas"]:
        try:
            api("sendMessage", chat_id=chat, text=r)
        except urllib.error.URLError as e:
            print("No se pudo responder:", e)


if __name__ == "__main__":
    {"recoger": recoger, "confirmar": confirmar}[sys.argv[1]]()
