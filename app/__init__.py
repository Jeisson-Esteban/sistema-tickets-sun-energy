"""Sistema de Gestión de Tickets de Soporte - Sun Energy.

API REST en Flask + SQLite. Roles: cliente, tecnico, admin.
"""
import sqlite3
import secrets
from datetime import datetime, timezone
from flask import Flask, g, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

ESTADOS = ["abierto", "asignado", "en_progreso", "resuelto", "cerrado"]
TRANSICIONES = {
    "abierto": {"asignado"},
    "asignado": {"en_progreso"},
    "en_progreso": {"resuelto"},
    "resuelto": {"cerrado", "en_progreso"},
    "cerrado": set(),
}
PRIORIDADES = {"baja", "media", "alta", "critica"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS usuarios(
  id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
  password TEXT NOT NULL, rol TEXT NOT NULL, token TEXT);
CREATE TABLE IF NOT EXISTS tickets(
  id INTEGER PRIMARY KEY, titulo TEXT NOT NULL, descripcion TEXT NOT NULL,
  prioridad TEXT NOT NULL, estado TEXT NOT NULL, cliente_id INTEGER NOT NULL,
  tecnico_id INTEGER, creado TEXT NOT NULL, cerrado TEXT);
CREATE TABLE IF NOT EXISTS comentarios(
  id INTEGER PRIMARY KEY, ticket_id INTEGER NOT NULL, autor_id INTEGER NOT NULL,
  texto TEXT NOT NULL, creado TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notificaciones(
  id INTEGER PRIMARY KEY, usuario_id INTEGER NOT NULL, ticket_id INTEGER NOT NULL,
  canal TEXT NOT NULL, mensaje TEXT NOT NULL, creado TEXT NOT NULL);
"""


def ahora():
    return datetime.now(timezone.utc).isoformat()


def create_app(db_path=":memory:", admin_email="admin@sunenergy.co", admin_password="Admin2026*"):
    app = Flask(__name__)
    app.config["DB"] = db_path
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    app.config["CONN"] = conn
    if not conn.execute("SELECT 1 FROM usuarios WHERE rol='admin'").fetchone():
        conn.execute("INSERT INTO usuarios(nombre,email,password,rol) VALUES(?,?,?,?)",
                     ("Administrador", admin_email, generate_password_hash(admin_password), "admin"))
        conn.commit()

    def db():
        return app.config["CONN"]

    def usuario_actual():
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return None
        return db().execute("SELECT * FROM usuarios WHERE token=?", (auth[7:],)).fetchone()

    def notificar(usuario_id, ticket_id, mensaje):
        for canal in ("email", "app"):
            db().execute(
                "INSERT INTO notificaciones(usuario_id,ticket_id,canal,mensaje,creado) VALUES(?,?,?,?,?)",
                (usuario_id, ticket_id, canal, mensaje, ahora()))

    def puede_ver(u, t):
        if u["rol"] == "admin":
            return True
        if u["rol"] == "tecnico":
            return t["tecnico_id"] == u["id"]
        return t["cliente_id"] == u["id"]

    # ---------------- autenticación ----------------
    def crear_usuario(d, rol):
        nombre, email, pwd = d.get("nombre", "").strip(), d.get("email", "").strip().lower(), d.get("password", "")
        if not nombre or not email or not pwd:
            return jsonify(error="Campos obligatorios: nombre, email, password"), 400
        if "@" not in email or "." not in email.split("@")[-1]:
            return jsonify(error="Email inválido"), 400
        if len(pwd) < 8:
            return jsonify(error="La contraseña debe tener al menos 8 caracteres"), 400
        if rol not in ("cliente", "tecnico", "admin"):
            return jsonify(error="Rol inválido"), 400
        if db().execute("SELECT 1 FROM usuarios WHERE email=?", (email,)).fetchone():
            return jsonify(error="El email ya está registrado"), 409
        cur = db().execute("INSERT INTO usuarios(nombre,email,password,rol) VALUES(?,?,?,?)",
                           (nombre, email, generate_password_hash(pwd), rol))
        db().commit()
        return jsonify(id=cur.lastrowid, nombre=nombre, email=email, rol=rol), 201

    @app.post("/auth/register")
    def register():
        """Registro público: solo crea clientes."""
        d = request.get_json(silent=True) or {}
        if d.get("rol", "cliente") != "cliente":
            return jsonify(error="El registro público solo crea clientes"), 403
        return crear_usuario(d, "cliente")

    @app.post("/usuarios")
    def crear_personal():
        """El administrador crea las cuentas del personal de soporte."""
        u = usuario_actual()
        if not u:
            return jsonify(error="No autenticado"), 401
        if u["rol"] != "admin":
            return jsonify(error="Solo el administrador crea personal de soporte"), 403
        d = request.get_json(silent=True) or {}
        return crear_usuario(d, d.get("rol", "tecnico"))

    @app.post("/auth/login")
    def login():
        d = request.get_json(silent=True) or {}
        u = db().execute("SELECT * FROM usuarios WHERE email=?", (d.get("email", "").strip().lower(),)).fetchone()
        if not u or not check_password_hash(u["password"], d.get("password", "")):
            return jsonify(error="Credenciales inválidas"), 401
        token = secrets.token_hex(16)
        db().execute("UPDATE usuarios SET token=? WHERE id=?", (token, u["id"]))
        db().commit()
        return jsonify(token=token, rol=u["rol"], id=u["id"])

    # ---------------- tickets ----------------
    @app.post("/tickets")
    def crear_ticket():
        u = usuario_actual()
        if not u:
            return jsonify(error="No autenticado"), 401
        if u["rol"] != "cliente":
            return jsonify(error="Solo los clientes crean tickets"), 403
        d = request.get_json(silent=True) or {}
        titulo, desc = d.get("titulo", "").strip(), d.get("descripcion", "").strip()
        prioridad = d.get("prioridad", "media")
        if not titulo or not desc:
            return jsonify(error="Título y descripción son obligatorios"), 400
        if prioridad not in PRIORIDADES:
            return jsonify(error="Prioridad inválida"), 400
        cur = db().execute(
            "INSERT INTO tickets(titulo,descripcion,prioridad,estado,cliente_id,creado) VALUES(?,?,?,?,?,?)",
            (titulo, desc, prioridad, "abierto", u["id"], ahora()))
        db().commit()
        return jsonify(id=cur.lastrowid, estado="abierto"), 201

    @app.get("/tickets")
    def listar():
        u = usuario_actual()
        if not u:
            return jsonify(error="No autenticado"), 401
        if u["rol"] == "admin":
            rows = db().execute("SELECT * FROM tickets").fetchall()
        elif u["rol"] == "tecnico":
            rows = db().execute("SELECT * FROM tickets WHERE tecnico_id=?", (u["id"],)).fetchall()
        else:
            rows = db().execute("SELECT * FROM tickets WHERE cliente_id=?", (u["id"],)).fetchall()
        return jsonify([dict(r) for r in rows])

    def obtener(tid):
        return db().execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone()

    @app.get("/tickets/<int:tid>")
    def ver(tid):
        u = usuario_actual()
        if not u:
            return jsonify(error="No autenticado"), 401
        t = obtener(tid)
        if not t:
            return jsonify(error="Ticket no encontrado"), 404
        if not puede_ver(u, t):
            return jsonify(error="Sin permiso sobre este ticket"), 403
        com = db().execute("SELECT * FROM comentarios WHERE ticket_id=? ORDER BY id", (tid,)).fetchall()
        return jsonify(ticket=dict(t), comentarios=[dict(c) for c in com])

    @app.put("/tickets/<int:tid>/asignar")
    def asignar(tid):
        u = usuario_actual()
        if not u:
            return jsonify(error="No autenticado"), 401
        if u["rol"] != "admin":
            return jsonify(error="Solo el administrador asigna tickets"), 403
        t = obtener(tid)
        if not t:
            return jsonify(error="Ticket no encontrado"), 404
        tec_id = (request.get_json(silent=True) or {}).get("tecnico_id")
        tec = db().execute("SELECT * FROM usuarios WHERE id=? AND rol='tecnico'", (tec_id,)).fetchone()
        if not tec:
            return jsonify(error="Técnico inválido"), 400
        if t["estado"] not in ("abierto", "asignado"):
            return jsonify(error="Solo se asignan tickets abiertos o asignados"), 409
        db().execute("UPDATE tickets SET tecnico_id=?, estado='asignado' WHERE id=?", (tec["id"], tid))
        notificar(tec["id"], tid, f"Se le asignó el ticket #{tid}")
        notificar(t["cliente_id"], tid, f"Su ticket #{tid} fue asignado a un técnico")
        db().commit()
        return jsonify(id=tid, estado="asignado", tecnico_id=tec["id"])

    @app.patch("/tickets/<int:tid>/estado")
    def cambiar_estado(tid):
        u = usuario_actual()
        if not u:
            return jsonify(error="No autenticado"), 401
        t = obtener(tid)
        if not t:
            return jsonify(error="Ticket no encontrado"), 404
        nuevo = (request.get_json(silent=True) or {}).get("estado")
        if nuevo not in ESTADOS:
            return jsonify(error="Estado inválido"), 400
        if nuevo == "cerrado":
            permitido = u["rol"] == "admin" or t["cliente_id"] == u["id"]
        else:
            permitido = u["rol"] == "tecnico" and t["tecnico_id"] == u["id"]
        if not permitido:
            return jsonify(error="Sin permiso para cambiar el estado"), 403
        if nuevo not in TRANSICIONES[t["estado"]]:
            return jsonify(error=f"Transición no permitida: {t['estado']} -> {nuevo}"), 409
        cerrado = ahora() if nuevo == "cerrado" else None
        db().execute("UPDATE tickets SET estado=?, cerrado=COALESCE(?,cerrado) WHERE id=?", (nuevo, cerrado, tid))
        notificar(t["cliente_id"], tid, f"Su ticket #{tid} cambió a {nuevo}")
        db().commit()
        return jsonify(id=tid, estado=nuevo)

    @app.post("/tickets/<int:tid>/comentarios")
    def comentar(tid):
        u = usuario_actual()
        if not u:
            return jsonify(error="No autenticado"), 401
        t = obtener(tid)
        if not t:
            return jsonify(error="Ticket no encontrado"), 404
        if not puede_ver(u, t):
            return jsonify(error="Sin permiso sobre este ticket"), 403
        texto = ((request.get_json(silent=True) or {}).get("texto") or "").strip()
        if not texto:
            return jsonify(error="El comentario no puede estar vacío"), 400
        cur = db().execute("INSERT INTO comentarios(ticket_id,autor_id,texto,creado) VALUES(?,?,?,?)",
                           (tid, u["id"], texto, ahora()))
        destino = t["cliente_id"] if u["id"] != t["cliente_id"] else t["tecnico_id"]
        if destino:
            notificar(destino, tid, f"Nuevo comentario en el ticket #{tid}")
        db().commit()
        return jsonify(id=cur.lastrowid), 201

    @app.get("/notificaciones")
    def notificaciones():
        u = usuario_actual()
        if not u:
            return jsonify(error="No autenticado"), 401
        rows = db().execute("SELECT * FROM notificaciones WHERE usuario_id=? ORDER BY id", (u["id"],)).fetchall()
        return jsonify([dict(r) for r in rows])

    # ---------------- reportes ----------------
    @app.get("/reportes/metricas")
    def metricas():
        u = usuario_actual()
        if not u:
            return jsonify(error="No autenticado"), 401
        if u["rol"] != "admin":
            return jsonify(error="Solo el administrador ve los reportes"), 403
        rows = db().execute("SELECT * FROM tickets").fetchall()
        por_estado = {e: sum(1 for r in rows if r["estado"] == e) for e in ESTADOS}
        cerrados = [r for r in rows if r["cerrado"]]
        horas = [(datetime.fromisoformat(r["cerrado"]) - datetime.fromisoformat(r["creado"])).total_seconds() / 3600
                 for r in cerrados]
        promedio = round(sum(horas) / len(horas), 2) if horas else 0.0
        por_tecnico = {}
        for r in rows:
            if r["tecnico_id"]:
                k = str(r["tecnico_id"])
                por_tecnico.setdefault(k, {"asignados": 0, "cerrados": 0})
                por_tecnico[k]["asignados"] += 1
                por_tecnico[k]["cerrados"] += 1 if r["estado"] == "cerrado" else 0
        return jsonify(total=len(rows), por_estado=por_estado,
                       promedio_horas_resolucion=promedio, por_tecnico=por_tecnico)

    return app
