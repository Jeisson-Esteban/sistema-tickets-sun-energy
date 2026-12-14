"""Utilidades de seguridad: tokens de sesión, contraseñas, límite de intentos y cabeceras."""
import hashlib
import secrets
import threading
import time
from collections import defaultdict, deque

from werkzeug.security import check_password_hash, generate_password_hash

PREFIJO_PORTADOR = "Bearer "

# Hash de una contraseña aleatoria: se verifica contra él cuando el correo no existe,
# para que el tiempo de respuesta no revele qué correos están registrados.
_HASH_FICTICIO = generate_password_hash(secrets.token_urlsafe(16))


def generar_token() -> str:
    return secrets.token_urlsafe(32)


def huella_token(token: str) -> str:
    """En la base de datos solo se guarda la huella SHA-256 del token, nunca el token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def extraer_token(encabezado_autorizacion: str) -> str | None:
    if not encabezado_autorizacion.startswith(PREFIJO_PORTADOR):
        return None
    token = encabezado_autorizacion[len(PREFIJO_PORTADOR):].strip()
    return token or None


def cifrar_contrasena(contrasena: str, metodo: str | None = None) -> str:
    return generate_password_hash(contrasena, method=metodo) if metodo else generate_password_hash(contrasena)


def verificar_contrasena(hash_guardado: str | None, contrasena: str) -> bool:
    if hash_guardado is None:
        check_password_hash(_HASH_FICTICIO, contrasena)
        return False
    return check_password_hash(hash_guardado, contrasena)


class LimitadorIntentos:
    """Bloquea una clave (origen + correo) tras N fallos dentro de una ventana de tiempo."""

    def __init__(self, maximo_intentos: int, ventana_segundos: float, reloj=time.monotonic):
        self._maximo = maximo_intentos
        self._ventana = ventana_segundos
        self._reloj = reloj
        self._fallos: dict[str, deque] = defaultdict(deque)
        self._candado = threading.Lock()

    def _depurar(self, clave: str, ahora: float) -> deque:
        fallos = self._fallos[clave]
        while fallos and ahora - fallos[0] > self._ventana:
            fallos.popleft()
        if not fallos:
            del self._fallos[clave]
        return fallos

    def esta_bloqueado(self, clave: str) -> bool:
        with self._candado:
            return len(self._depurar(clave, self._reloj())) >= self._maximo

    def registrar_fallo(self, clave: str) -> None:
        with self._candado:
            ahora = self._reloj()
            self._depurar(clave, ahora)
            self._fallos[clave].append(ahora)

    def reiniciar(self, clave: str) -> None:
        with self._candado:
            self._fallos.pop(clave, None)


CABECERAS_SEGURIDAD = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "Cache-Control": "no-store",
}


def aplicar_cabeceras_seguridad(respuesta):
    for nombre, valor in CABECERAS_SEGURIDAD.items():
        respuesta.headers.setdefault(nombre, valor)
    return respuesta
