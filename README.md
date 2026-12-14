# Sistema de Gestión de Tickets de Soporte – Sun Energy

API REST en Python (Flask + SQLite) con suite de pruebas en pytest.
Proyecto de la Semana 8 – Pruebas de Software y Aseguramiento de la Calidad (UNIMINUTO).

## Ejecutar las pruebas
```bash
pip install -r requirements.txt
python -m pytest -v --cov=app
```

## Estructura
- `app/__init__.py`: API (registro/login, tickets, asignación, estados, comentarios, notificaciones, métricas).
- `tests/test_unitarias.py`: casos CP01–CP20.
- `tests/test_integracion_aceptacion.py`: casos CI01–CI03 y CA01–CA04.
- `reporte_v1_0.xml` / `reporte_v1_1.xml`: resultados JUnit de cada versión.

Historial: `v1.0` (6 fallas, 5 defectos) → `v1.1` (27/27 casos aprobados, 91 % de cobertura).
