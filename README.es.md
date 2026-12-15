# Financial GPS with AI

[English](README.md) | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

Sistema modular de gestión y control de finanzas personales en Python, impulsado por un **agente de inteligencia artificial multimodal** capaz de operar mediante **notas de voz** y **entrada por teclado**.

## Propósito del proyecto

**Financial GPS with AI** combina la estructura contable del control de flujo de caja (clasificación de movimientos, trazabilidad por medios de pago, control presupuestal y métricas de salud financiera) con una interfaz gráfica en Tkinter y un agente conversacional para registrar operaciones y consultar análisis diarios sin fricción.

## Capacidades principales

* **Control de flujo de caja y presupuestos:** Clasificación en cinco módulos (`INGRESOS`, `COSTO DE VIDA`, `COSTOS NO ESENCIALES`, `AHORRO`, `DEUDA`), encadenamiento mensual de saldos (`AUTO` / `MANUAL`), regla presupuestal sugerida (`50/30/5/15`) y alertas de desviación.
* **Trazabilidad por medios de pago:** Seguimiento por cuenta o método de pago (`Nequi`, `Bancolombia`, `Daviplata`, `Mercado pago`, `Paypal`, `Binance`, `Efectivo`, `BBVA`, `Rappi Pay`, `AV. VILLAS` y personalizados).
* **Agente de IA multimodal (voz y teclado):** Captura de micrófono o archivos de audio (`.ogg`, `.opus`, `.mp3`, `.wav`, `.m4a`, `.flac`, `.webm`, `.aac`, `.wma`), transcripción multilingüe con Whisper y extracción estructurada de montos, fechas, categorías y medios de pago, con detección de ambigüedades antes de guardar.
* **Interfaz multilingüe (8 idiomas):** Selector de idioma en vivo desde la barra lateral (`Español`, `English`, `Português`, `Français`, `Deutsch`, `Italiano`, `日本語`, `简体中文`) con persistencia local en `.ui_prefs.json` y soporte tipográfico CJK en gráficos.
* **Consultas y análisis bajo demanda:** Resúmenes por período, balance anualizado, 10 vistas gráficas en Matplotlib, tablas comparativas, DataFrames con Pandas y exportación a Excel (`.xlsx`).

## Estructura del proyecto

```text
GITHUB/
├── app.py             # Interfaz gráfica Tkinter (Menú Maestro con 6 módulos)
├── agente.py          # Captura de voz, Whisper, enrutamiento LLM y NLU financiero
├── motor.py           # Reglas de negocio, validación, indicadores y consultas
├── datos.py           # Persistencia SQLite (financial_gps.db), catálogos y exportación
├── requirements.txt   # Dependencias de Python
├── README.md          # Documentación (English)
├── README.es.md       # Documentación (Español)
├── README.pt.md       # Documentación (Português)
├── README.fr.md       # Documentación (Français)
├── README.de.md       # Documentación (Deutsch)
├── README.it.md       # Documentación (Italiano)
├── README.ja.md       # Documentación (日本語)
└── README.zh.md       # Documentación (简体中文)
```

> Al ejecutarse por primera vez, `datos.py` crea automáticamente la base de datos local `financial_gps.db` en la misma carpeta.

## Arquitectura del sistema

El proyecto separa la interfaz gráfica, la lógica financiera, la persistencia y el agente de IA:

```mermaid
flowchart LR
    U["Usuario (Voz / Teclado)"] --> APP["app.py - MenuMaestroGPSApp"]
    APP --> AG["agente.py - AgenteFinancieroIA"]
    APP --> MO["motor.py - MotorFinanciero"]
    APP --> DA["datos.py - RepositorioFinanciero"]
    AG -->|"Voz -> Texto"| WH["Whisper + FFmpeg"]
    AG -->|"NLU JSON"| LLM["ClienteIA (OpenCode / Ollama / Fallback local)"]
    AG -->|"parsear_importe()"| MO
    MO -->|"Consultas y registros"| DA
    DA --> DB[("financial_gps.db (SQLite)")]
    DA --> EX["Pandas DataFrame / Excel (.xlsx)"]
```

### 1. `datos.py` — Persistencia, catálogos y exportación

Módulo independiente sin dependencias de Tkinter ni de IA.

* **Tablas SQLite en `RepositorioFinanciero`:**
  * `movimientos`: `id`, `anio`, `mes`, `fecha`, `tipo`, `concepto`, `descripcion`, `importe`, `medio_pago`, `created_at`.
  * `categorias`: catálogo editable por tipo de movimiento.
  * `medios_pago`: catálogo editable de cuentas y medios de pago.
  * `config_saldos`: saldo inicial por `(anio, mes)` en modo `AUTO` o `MANUAL`.
  * `presupuestos`: porcentajes sugeridos por tipo (`PORC_SUGERIDO_DEFAULT`).
* **Consultas y exportación:** CRUD completo de movimientos y catálogos, `movimientos_dataframe()` (Pandas) y `exportar_excel()` (OpenPyXL con hojas `ANUALIZADO` y `MOVIMIENTOS`).

### 2. `motor.py` — Lógica financiera, validación e indicadores

Consume `RepositorioFinanciero` mediante inyección de dependencias, sin acceso directo a SQL ni a Tkinter.

* **Validación y formato:** `validar_movimiento()`, `parsear_importe()` (soporta abreviaciones como `"45k"`, `"45 mil"` o `"1.5 millones"`), `fmt_moneda()` y `fmt_pct()`.
* **Motor de cálculo (`MotorFinanciero`):**
  * `registrar_operacion()`: valida reglas de negocio antes de persistir.
  * `calcular_mes()`: calcula saldo inicial, entradas, salidas, flujo neto, saldo final, resumen y distribución porcentual por medio de pago, flujo de caja real vs. sugerido, alertas presupuestales y desglose por categoría.
  * `calcular_anio_completo()`: encadena los 12 meses (`ENERO`–`DICIEMBRE`) y consolida el bloque `ANUALIZADO`.
  * `responder_consulta()`: genera resúmenes textuales y alertas para consultas bajo demanda.

### 3. `agente.py` — Voz, transcripción e inteligencia artificial

Procesa entradas multimodales sin acoplamiento con Tkinter ni con SQLite.

* **Audio y reconocimiento de voz:** `GrabadorVoz` (`16000 Hz` mono con `sounddevice`, `numpy` y `scipy`), normalización con `buscar_ffmpeg()`, `convertir_a_wav()` y `consolidar_audios()`, y transcripción mediante `transcribir_audio_con_idioma()` usando Whisper (`--output_format json`) en 9 idiomas (`Automático`, `Español`, `Inglés`, `Portugués`, `Francés`, `Alemán`, `Italiano`, `Japonés`, `Chino simplificado`).
* **Enrutamiento LLM (`ClienteIA`):** OpenCode CLI (`opencode/deepseek-v4.1-flash-free`) con detección de límite de cuota y fallback automático a Ollama local (`http://localhost:11434`, `ollama/qwen2.5:3b`).
* **NLU financiero (`AgenteFinancieroIA`):** `interpretar_mensaje()` y `procesar_audio()` identifican intención (`registro`, `consulta` o `aclaracion`), extraen múltiples operaciones por frase, detectan ambigüedades, refinan categorías por contexto y cuentan con respaldo determinístico local (`_fallback_local`).

### 4. `app.py` — Menú Maestro en Tkinter

Interfaz gráfica (`MenuMaestroGPSApp`) con barra lateral de navegación, selector global de año/mes e idioma (`UI_LANGUAGES`: 8 idiomas en vivo con soporte CJK en Matplotlib) y tira permanente de KPIs (`SALDO INICIAL`, `ENTRADAS`, `SALIDAS`, `FLUJO NETO`, `SALDO FINAL`).

1. **Inicio · Menú Maestro:** tarjetas de acceso rápido y alertas de presupuesto del período.
2. **Análisis y Gráficos:** 10 vistas con gráficos Matplotlib y tablas sincronizadas (`Saldos y Movimientos`, `Flujo de Caja Resumido`, `Distribución %`, `Resumen por Medios de Pago`, desgloses por los 5 tipos y `Anualizado`).
3. **Agente IA (Voz y Chat):** grabación de micrófono, carga de archivos de audio, chat en lenguaje natural para registro o consultas y vista previa editable antes de guardar (o guardado automático opcional).
4. **Registrar / Editar:** formulario manual con calendario y panel de control presupuestal.
5. **Historial de Movimientos:** búsqueda en vivo, filtro por tipo, edición con doble clic y eliminación.
6. **Catálogos y Presupuesto:** administración local de categorías, medios de pago y saldos iniciales por mes.

## Requisitos e instalación

1. **Python 3.10+** (con `sqlite3` y `tkinter` incluidos).
2. **FFmpeg** instalado en el sistema (requerido para convertir notas de voz en `.ogg`, `.opus`, `.mp3` o `.m4a`).
3. **Motor de IA opcional:** OpenCode CLI o Ollama activo en `http://localhost:11434` (si ninguno está disponible, el agente opera con el detector determinístico local).
4. Instalar dependencias desde la carpeta del proyecto:

```powershell
pip install -r requirements.txt
```

Paquetes incluidos en `requirements.txt`:

* `matplotlib>=3.8.0`
* `numpy>=1.26.0`
* `openai-whisper>=20231117`
* `openpyxl>=3.1.2`
* `pandas>=2.2.0`
* `scipy>=1.12.0`
* `sounddevice>=0.4.6`
* `tkcalendar>=1.6.1`

## Ejecución

### Interfaz gráfica (Menú Maestro)

```powershell
python app.py
```

### Uso programático de los módulos

#### Registro y consulta financiera (`datos.py` y `motor.py`)

```python
from datos import RepositorioFinanciero
from motor import MotorFinanciero

repo = RepositorioFinanciero()
motor = MotorFinanciero(repo)

motor.registrar_operacion(
    fecha_iso="2026-12-15",
    tipo="COSTO DE VIDA",
    concepto="🚗 Transporte",
    medio_pago="Nequi",
    importe=15000,
    descripcion="Transporte urbano",
)

print(motor.responder_consulta(anio=2026, mes="DICIEMBRE"))
```

#### Interpretación en lenguaje natural (`agente.py`)

```python
from datos import RepositorioFinanciero
from motor import MotorFinanciero
from agente import AgenteFinancieroIA

repo = RepositorioFinanciero()
motor = MotorFinanciero(repo)
agente = AgenteFinancieroIA()

resultado, aviso = agente.interpretar_mensaje(
    "Hoy gasté 28 mil en almuerzo por Nequi",
    cats_db=repo.obtener_categorias(),
    mps_db=repo.obtener_medios_pago(),
)

for mv in resultado["movimientos"]:
    motor.registrar_operacion(**mv)
```
