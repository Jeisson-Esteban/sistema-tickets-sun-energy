import os, subprocess, sys
SRC = os.path.join(os.path.dirname(__file__), "app", "__init__.py")
orig = open(SRC).read()
MUT = [
 ("M01 longitud mínima de contraseña 8→6", "if len(pwd) < 8:", "if len(pwd) < 6:"),
 ("M02 login acepta cualquier contraseña", 'if not u or not check_password_hash(u["password"], d.get("password", "")):', "if not u:"),
 ("M03 técnico puede crear tickets", 'if u["rol"] != "cliente":\n            return jsonify(error="Solo los clientes crean tickets")', 'if u["rol"] == "admin":\n            return jsonify(error="Solo los clientes crean tickets")'),
 ("M04 estado inicial 'asignado'", '(titulo, desc, prioridad, "abierto", u["id"], ahora())', '(titulo, desc, prioridad, "asignado", u["id"], ahora())'),
 ("M05 asignar no verifica rol técnico", "WHERE id=? AND rol='tecnico'", "WHERE id=?"),
 ("M06 técnico ve todos los tickets", '"SELECT * FROM tickets WHERE tecnico_id=?", (u["id"],)', '"SELECT * FROM tickets WHERE ?", (1,)'),
 ("M07 notificación solo por un canal", 'for canal in ("email", "app"):', 'for canal in ("app",):'),
 ("M08 cerrar sin ser dueño del ticket", 'permitido = u["rol"] == "admin" or t["cliente_id"] == u["id"]', "permitido = True"),
 ("M09 métricas cuentan cerrados mal", 'por_tecnico[k]["cerrados"] += 1 if r["estado"] == "cerrado" else 0', 'por_tecnico[k]["cerrados"] += 1'),
 ("M10 comentario vacío permitido", 'if not texto:\n            return jsonify(error="El comentario no puede estar vacío"), 400', 'if texto is None:\n            return jsonify(error="El comentario no puede estar vacío"), 400'),
]
muertos = 0
try:
    for nombre, a, b in MUT:
        assert orig.count(a) == 1, nombre
        open(SRC, "w").write(orig.replace(a, b))
        r = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider"], cwd=os.path.dirname(os.path.abspath(__file__)), capture_output=True, text=True)
        estado = "detectado" if r.returncode != 0 else "SOBREVIVE"
        muertos += r.returncode != 0
        print(f"{nombre}: {estado}", flush=True)
finally:
    open(SRC, "w").write(orig)
print(f"Puntaje de mutación: {muertos}/{len(MUT)}")
