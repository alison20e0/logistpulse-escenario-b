# Equipo · Proyecto final Diseño de Sistemas · Escenario B

## Reparto

| Rol | Integrante | Patrones | Exposición (12 min) | Archivos que sube |
|---|---|---|---|---|
| A · Coordinación | ______ | Strategy | Mapa (2:00) + Strategy (1:20) | `informe/MAPA_PATRONES.md`, §1 de `informe/ANALISIS_ESCENARIO_B.md` |
| B | ______ | Observer + Decorator | Observer (1:20) + observador defectuoso en la demo (1:00) | §4 Riesgos |
| C · Dueño del escenario | ______ | Adapter + Command | Adapter a fondo (1:20) | `demo/demo_escenario_b.py`, `demo/test_demo_escenario_b.py`, §3 Costos |
| D | ______ | Template Method + ADR | ADR-002 (3:00) | `informe/ADR-002-proveedor-ia.md`, §2 Alternativas |
| E · Evidencia | ______ | — | Demo en vivo (2:00) | `.github/workflows/ci-escenario-b.yml`, §5 + evidencia + declaración de IA |

## Comandos de verificación

```bash
make test-diseno                                         # 14 pruebas base
cd deberes/diseno-sistemas && python3 -m pytest demo -q  # 4 pruebas de la demo
python3 deberes/diseno-sistemas/demo/demo_escenario_b.py # salida que se muestra en vivo
make autonomia                                           # cifras de nivel 1 vs nivel 2
```

## Flujo en GitHub

Una sola vez (A):
1. Crear un repositorio **privado** y subir el proyecto completo en `main`.
2. *Settings → Collaborators*: invitar a los otros cuatro.
3. Opcional: *Settings → Branches*, regla para `main` que exija pull request con 1 aprobación.

Cada integrante, con su propia cuenta:
```bash
git clone <url-del-repo> && cd logistpulse-proyecto-final
git config user.name "Nombre Apellido"       # su nombre real: así aparece en el historial
git config user.email "correo@estud.usfq.edu.ec"
git switch -c rol-c-demo                     # una rama por rol: rol-a-mapa, rol-b-riesgos, ...
# copiar o editar SOLO sus archivos
git add deberes/diseno-sistemas/demo/
git commit -m "Demo escenario B: proveedor B por Adapter y fallback"
git push -u origin rol-c-demo
```
Luego abrir el pull request en GitHub; otro integrante lo revisa y lo aprueba; esperar el check verde de `ci-escenario-b` y hacer *merge*.

Orden sugerido para evitar conflictos: C (demo) → D (ADR) → A (mapa + informe base) → B y E (sus secciones del informe, en commits separados).

## Reglas
- No modificar nada dentro de `base/agent`: es lo que el proyecto pide demostrar.
- Cada quien sube su parte con su cuenta; el historial cuenta para el factor individual.
- Las secciones del informe se editan en la [versión en Claude Doc](https://claude.ai/artifact/3KHXb6vkN7VmNMzAqQGFLq) y se copian al `.md` antes del commit, o se editan directo en el `.md`: elijan una sola fuente.
