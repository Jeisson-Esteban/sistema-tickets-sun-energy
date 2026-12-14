"""Prueba de mutación: introduce un defecto a la vez y verifica que la suite lo detecte.

Uso:  python mutacion.py
Cada mutante debe hacer fallar al menos una prueba ("detectado"). Si la suite sigue en verde,
el mutante "SOBREVIVE" y hace falta una prueba nueva. El código original siempre se restaura.
"""
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))

# (identificador y descripción, archivo, texto original, texto mutado)
MUTANTES = [
    ("M01 longitud mínima de contraseña 8 a 6", "aplicacion/validaciones.py",
     "if len(valor) < dominio.LONGITUD_MINIMA_CONTRASENA:", "if len(valor) < dominio.LONGITUD_MINIMA_CONTRASENA - 2:"),
    ("M02 contraseña sin exigir letras y números", "aplicacion/validaciones.py",
     "if not (any(c.isalpha() for c in valor) and any(c.isdigit() for c in valor)):", "if False:"),
    ("M03 textos sin límite de longitud", "aplicacion/validaciones.py",
     "if len(valor) > longitud_maxima:", "if False:"),
    ("M04 identificador acepta booleanos y negativos", "aplicacion/validaciones.py",
     "if isinstance(valor, bool) or not isinstance(valor, int) or valor <= 0:", "if not isinstance(valor, int):"),
    ("M05 ingreso acepta cualquier contraseña", "aplicacion/servicios/autenticacion.py",
     "if not verificar_contrasena(contrasena_hash, contrasena):", "if contrasena_hash is None:"),
    ("M06 sin bloqueo por intentos fallidos", "aplicacion/servicios/autenticacion.py",
     "if self._limitador.esta_bloqueado(clave_limite):", "if False:"),
    ("M07 token guardado en texto plano", "aplicacion/servicios/autenticacion.py",
     "repos.usuarios.guardar_sesion(usuario.id, huella_token(token), expira_en)",
     "repos.usuarios.guardar_sesion(usuario.id, token, expira_en)"),
    ("M08 registro público permite cualquier rol", "aplicacion/servicios/autenticacion.py",
     'if datos.get("rol", ROL_CLIENTE) != ROL_CLIENTE:', "if False:"),
    ("M09 ingreso exitoso no reinicia el conteo de fallos", "aplicacion/servicios/autenticacion.py",
     "self._limitador.reiniciar(clave_limite)", "pass"),
    ("M10 sesión nunca vence", "aplicacion/repositorios.py",
     "WHERE token_hash = ? AND token_expira_en > ?", "WHERE token_hash = ? AND ? IS NOT NULL"),
    ("M11 técnico puede crear tickets", "aplicacion/servicios/tickets.py",
     'if not actor.es_cliente:\n            raise PermisoDenegado("Solo los clientes crean tickets")',
     'if actor.es_administrador:\n            raise PermisoDenegado("Solo los clientes crean tickets")'),
    ("M12 técnico puede asignar tickets", "aplicacion/servicios/tickets.py",
     'if not actor.es_administrador:\n            raise PermisoDenegado("Solo el administrador asigna tickets")',
     'if actor.es_cliente:\n            raise PermisoDenegado("Solo el administrador asigna tickets")'),
    ("M13 asignar no verifica rol técnico", "aplicacion/servicios/tickets.py",
     "repos.usuarios.buscar_por_id_y_rol(tecnico_id, dominio.ROL_TECNICO)",
     "repos.usuarios.buscar_por_id_y_rol(tecnico_id, dominio.ROL_TECNICO) or repos.usuarios.buscar_por_id_y_rol(tecnico_id, dominio.ROL_CLIENTE)"),
    ("M14 se asignan tickets en cualquier estado", "aplicacion/servicios/tickets.py",
     "if ticket.estado not in dominio.ESTADOS_ASIGNABLES:", "if False:"),
    ("M15 sin validar transiciones de estado", "aplicacion/servicios/tickets.py",
     "if not dominio.transicion_permitida(ticket.estado, nuevo_estado):", "if False:"),
    ("M16 comentario notifica siempre al técnico", "aplicacion/servicios/tickets.py",
     "destinatario = ticket.cliente_id if actor.id != ticket.cliente_id else ticket.tecnico_id",
     "destinatario = ticket.tecnico_id"),
    ("M17 detalle sin control de permisos", "aplicacion/servicios/tickets.py",
     "ticket = _obtener_ticket_visible(repos, actor, ticket_id)\n            comentarios",
     "ticket = _obtener_ticket(repos, ticket_id)\n            comentarios"),
    ("M18 cerrar sin ser dueño del ticket", "aplicacion/dominio.py",
     "return usuario.es_administrador or ticket.cliente_id == usuario.id", "return True"),
    ("M19 técnico ve todos los tickets", "aplicacion/dominio.py",
     "return ticket.tecnico_id == usuario.id\n    return ticket.cliente_id", "return True\n    return ticket.cliente_id"),
    ("M20 cualquier técnico cambia el estado", "aplicacion/dominio.py",
     "return usuario.es_tecnico and ticket.tecnico_id == usuario.id", "return usuario.es_tecnico"),
    ("M21 no se puede reabrir un ticket resuelto", "aplicacion/dominio.py",
     "ESTADO_RESUELTO: {ESTADO_CERRADO, ESTADO_EN_PROGRESO},", "ESTADO_RESUELTO: {ESTADO_CERRADO},"),
    ("M22 notificación solo por un canal", "aplicacion/servicios/notificaciones.py",
     "for canal in CANALES_NOTIFICACION:", "for canal in CANALES_NOTIFICACION[:1]:"),
    ("M23 métricas cuentan cerrados mal", "aplicacion/servicios/reportes.py",
     "if t.estado == dominio.ESTADO_CERRADO:", "if True:"),
    ("M24 cualquier usuario crea personal", "aplicacion/servicios/usuarios.py",
     'if not actor.es_administrador:\n            raise PermisoDenegado("Solo el administrador crea personal',
     'if False:\n            raise PermisoDenegado("Solo el administrador crea personal'),
    ("M25 personal con cualquier rol", "aplicacion/servicios/usuarios.py",
     "if rol not in ROLES_PERSONAL:", "if False:"),
    ("M26 sin cabeceras de seguridad", "aplicacion/seguridad.py",
     "respuesta.headers.setdefault(nombre, valor)", "pass"),
    ("M27 los fallos de ingreso nunca vencen", "aplicacion/seguridad.py",
     "while fallos and ahora - fallos[0] > self._ventana:", "while False:"),
    ("M28 transacción confirma en vez de revertir", "aplicacion/base_datos.py",
     "self._conexion.rollback()", "self._conexion.commit()"),
    ("M29 rutas protegidas sin exigir sesión", "aplicacion/rutas/comun.py",
     "if usuario is None:\n            raise NoAutenticado()", "if False:\n            raise NoAutenticado()"),
    ("M30 error interno expone el detalle", "aplicacion/errores.py",
     'return jsonify(error="Error interno del servidor"), 500', "return jsonify(error=str(error)), 500"),
]


def leer(ruta: str) -> str:
    with open(ruta, encoding="utf-8", newline="") as archivo:
        return archivo.read()


def escribir(ruta: str, contenido: str) -> None:
    with open(ruta, "w", encoding="utf-8", newline="") as archivo:
        archivo.write(contenido)


def ejecutar_suite() -> bool:
    """True si la suite pasa completa."""
    resultado = subprocess.run(
        [sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider"],
        cwd=RAIZ, capture_output=True, text=True)
    return resultado.returncode == 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not ejecutar_suite():
        print("La suite no pasa sobre el código original; corrija eso antes de mutar.")
        return 1
    detectados = 0
    for nombre, archivo, original, mutado in MUTANTES:
        ruta = os.path.join(RAIZ, archivo)
        contenido = leer(ruta)
        assert contenido.count(original) == 1, f"{nombre}: el texto original no aparece exactamente una vez"
        try:
            escribir(ruta, contenido.replace(original, mutado))
            detectado = not ejecutar_suite()
        finally:
            escribir(ruta, contenido)
        detectados += detectado
        print(f"{nombre}: {'detectado' if detectado else 'SOBREVIVE'}", flush=True)
    print(f"Puntaje de mutación: {detectados}/{len(MUTANTES)}")
    return 0 if detectados == len(MUTANTES) else 1


if __name__ == "__main__":
    sys.exit(main())
