# Sistema de Gestión de Tickets de Soporte – Sun Energy

API REST en Python (Flask + SQLite) con su suite de pruebas en pytest.
Proyecto de la Semana 8 de Pruebas de Software y Aseguramiento de la Calidad (UNIMINUTO).

## Ejecutar

```bash
pip install -r requirements.txt

# Pruebas: 197 casos, cobertura de líneas y ramas del 100 %
python -m pytest -v --cov=aplicacion --cov-branch

# Prueba de mutación: 30 mutantes, todos deben quedar "detectado"
python mutacion.py

# API local (las credenciales del administrador inicial llegan por variables de entorno)
export TICKETS_ADMINISTRADOR_CORREO=administrador@sunenergy.co
export TICKETS_ADMINISTRADOR_CONTRASENA='una-clave-segura-123'
python ejecutar.py
```

Las variables disponibles se listan en `.env.ejemplo`. La aplicación lee directamente las variables de entorno y no carga un archivo `.env` por sí sola.

## Arquitectura

```
aplicacion/
├── __init__.py          crear_aplicacion(): fábrica que arma todas las capas
├── configuracion.py     Configuración desde variables de entorno (sin secretos en el código)
├── dominio.py           Entidades, roles, estados, transiciones y políticas de acceso (sin Flask ni SQL)
├── validaciones.py      Tipo, contenido y tamaño de los datos de entrada
├── seguridad.py         Tokens, contraseñas, límite de intentos y cabeceras HTTP
├── errores.py           Excepciones del negocio y su traducción a respuestas JSON
├── base_datos.py        Esquema SQLite y transacciones atómicas
├── repositorios.py      Consultas SQL parametrizadas
├── servicios/           Casos de uso: autenticación, usuarios, tickets, notificaciones, reportes
└── rutas/               Blueprints de Flask: solo traducen HTTP ↔ servicios
pruebas/
├── prueba_unitarias.py              CP01–CP29 (componente, caja negra)
├── prueba_integracion_aceptacion.py CI01–CI03 y CA01–CA04
├── prueba_reglas_negocio.py         CN01–CN31 (casos borde y reglas)
├── prueba_seguridad.py              CS01–CS19
└── prueba_componentes_internos.py   CU01–CU22 (dominio, validaciones, seguridad, base de datos)
evidencias/                          Reportes JUnit y resultados de mutación por versión
```

Las dependencias van en un solo sentido: `rutas → servicios → repositorios/dominio`. Las reglas de negocio no conocen Flask, y las rutas no contienen lógica.

## Endpoints

| Método | Ruta | Quién |
|---|---|---|
| POST | `/autenticacion/registro` | Público (solo crea clientes) |
| POST | `/autenticacion/ingreso` | Público |
| POST | `/autenticacion/salida` | Con sesión |
| POST | `/usuarios` | Administrador (crea técnicos o administradores) |
| POST / GET | `/tickets` | Cliente crea; cada rol lista lo suyo |
| GET | `/tickets/<id>` | Dueño, técnico asignado o administrador |
| PUT | `/tickets/<id>/asignar` | Administrador |
| PATCH | `/tickets/<id>/estado` | Técnico asignado; cierra el cliente dueño o el administrador |
| POST | `/tickets/<id>/comentarios` | Quien puede ver el ticket |
| GET | `/notificaciones` | Con sesión (solo las propias) |
| GET | `/reportes/metricas` | Administrador |

Los campos JSON van en español: `nombre`, `correo`, `contrasena`, `titulo`, `descripcion`, `prioridad`, `estado`, `tecnico_id`, `texto`. Para autenticarse se envía la cabecera `Authorization: Bearer <token>`.

## Seguridad (v2.0)

| Riesgo en v1.1 | Corrección |
|---|---|
| Correo y contraseña del administrador quemados en el código | Se leen de variables de entorno. Sin ellas la aplicación no arranca, y la contraseña debe cumplir la política. |
| Tokens guardados en texto plano en la base de datos | Solo se guarda la huella SHA-256. El token tiene 256 bits de entropía. |
| Sesiones sin vencimiento ni cierre | Vencen a las 8 h (configurable). Existe `/autenticacion/salida`, y un ingreso nuevo invalida la sesión anterior. |
| Ingreso sin límite de intentos (fuerza bruta) | Bloqueo tras 5 fallos en 15 minutos por origen y correo (HTTP 429). |
| Diferencia de tiempo revelaba qué correos existen | Se verifica contra un hash ficticio cuando el correo no existe, y la respuesta es idéntica. |
| Tipos inesperados (`123`, listas) provocaban error 500 | Se validan el tipo, el contenido y la longitud máxima de cada campo (HTTP 400). |
| Cuerpos de tamaño ilimitado | Límite de 64 KB por solicitud (HTTP 413). |
| Contraseña débil (solo longitud) | Entre 8 y 128 caracteres, con letras y números. |
| Escrituras sin transacción sobre una conexión compartida entre hilos | Cada operación es atómica (confirma o revierte completa) y está protegida por un candado. |
| Esquema sin restricciones | Llaves foráneas y `CHECK` sobre rol, estado, prioridad y canal. |
| Sin cabeceras de seguridad | `nosniff`, `X-Frame-Options: DENY`, CSP restrictiva, `Cache-Control: no-store`. |
| Errores internos podían filtrar detalles | Manejadores JSON genéricos. La traza solo queda en el registro del servidor. |

Recomendaciones para producción: servir detrás de HTTPS con un servidor WSGI (no `ejecutar.py`) y, si hay un proxy inverso, configurar `ProxyFix` para que el límite de intentos vea la IP real. Si se despliegan varios procesos, conviene un límite de intentos compartido (por ejemplo con Redis).

## Historial

- v1.0: 24/32 aprobados, defectos BUG-01 a BUG-06.
- v1.1: 32/32 aprobados. Casos CP26–CP29 agregados por mutación (36/36, mutación 10/10, cobertura del 91 %).
- v2.0: arquitectura por capas, todo en español y endurecimiento de seguridad. 197/197 aprobados, mutación 30/30 y cobertura de líneas y ramas del 100 % (`evidencias/reporte_v2_0.xml`, `evidencias/mutacion_v2.txt`).
