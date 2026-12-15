# Financial GPS with AI

[English](README.md) | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

A modular personal finance management and cash-flow control system built in Python, powered by a **multimodal AI agent** capable of operating via **voice notes** and **keyboard input**.

## Project Purpose

**Financial GPS with AI** pairs structured personal accounting and cash-flow management (transaction classification, multi-payment-method traceability, budget rules, and financial health metrics) with a Tkinter desktop UI and an intelligent conversational agent to log transactions and run on-demand analyses effortlessly.

## Key Capabilities

* **Cash-flow & budget control:** Classifies transactions across five core modules (`INGRESOS`, `COSTO DE VIDA`, `COSTOS NO ESENCIALES`, `AHORRO`, `DEUDA`), chains monthly opening balances (`AUTO` / `MANUAL`), tracks the suggested budget rule (`50/30/5/15`), and flags budget deviations.
* **Payment-method traceability:** Tracks inflows, outflows, and net cash flow per account or payment method (`Nequi`, `Bancolombia`, `Daviplata`, `Mercado pago`, `Paypal`, `Binance`, `Efectivo`, `BBVA`, `Rappi Pay`, `AV. VILLAS`, plus custom methods).
* **Multimodal AI agent (voice & keyboard):** Records microphone audio or imports audio files (`.ogg`, `.opus`, `.mp3`, `.wav`, `.m4a`, `.flac`, `.webm`, `.aac`, `.wma`), transcribes speech across multiple languages with Whisper, and extracts structured amounts, dates, categories, and payment methods while checking for ambiguities before saving.
* **Multi-language desktop UI (8 languages):** Live sidebar language switcher (`Español`, `English`, `Português`, `Français`, `Deutsch`, `Italiano`, `日本語`, `简体中文`) persisted locally in `.ui_prefs.json`, with CJK font support across Matplotlib charts.
* **On-demand queries & reporting:** Period summaries, annualized dashboards, 10 interactive Matplotlib views, synchronized data tables, Pandas DataFrames, and Excel (`.xlsx`) export.

## Project Structure

```text
GITHUB/
├── app.py             # Tkinter GUI (Master Menu integrating 6 modules)
├── agente.py          # Voice capture, Whisper transcription, LLM routing, and financial NLU
├── motor.py           # Business rules, validation, financial indicators, and queries
├── datos.py           # SQLite persistence (financial_gps.db), catalogs, and Excel export
├── requirements.txt   # Python dependencies
├── README.md          # Documentation (English)
├── README.es.md       # Documentation (Español)
├── README.pt.md       # Documentation (Português)
├── README.fr.md       # Documentation (Français)
├── README.de.md       # Documentation (Deutsch)
├── README.it.md       # Documentation (Italiano)
├── README.ja.md       # Documentation (日本語)
└── README.zh.md       # Documentation (简体中文)
```

> On first launch, `datos.py` automatically initializes the local SQLite database `financial_gps.db` inside the project directory.

## System Architecture

The codebase separates UI, financial business logic, data persistence, and AI/voice processing into decoupled layers:

```mermaid
flowchart LR
    U["User (Voice / Keyboard)"] --> APP["app.py - MenuMaestroGPSApp"]
    APP --> AG["agente.py - AgenteFinancieroIA"]
    APP --> MO["motor.py - MotorFinanciero"]
    APP --> DA["datos.py - RepositorioFinanciero"]
    AG -->|"Speech -> Text"| WH["Whisper + FFmpeg"]
    AG -->|"NLU JSON"| LLM["ClienteIA (OpenCode / Ollama / Local fallback)"]
    AG -->|"parsear_importe()"| MO
    MO -->|"Queries & records"| DA
    DA --> DB[("financial_gps.db (SQLite)")]
    DA --> EX["Pandas DataFrame / Excel (.xlsx)"]
```

### 1. `datos.py` — Persistence, Catalogs & Export

Standalone persistence layer with no dependencies on Tkinter or AI modules.

* **SQLite tables managed by `RepositorioFinanciero`:**
  * `movimientos`: `id`, `anio`, `mes`, `fecha`, `tipo`, `concepto`, `descripcion`, `importe`, `medio_pago`, `created_at`.
  * `categorias`: editable category catalog per transaction type.
  * `medios_pago`: editable catalog of accounts and payment methods.
  * `config_saldos`: opening balance per `(anio, mes)` in `AUTO` or `MANUAL` mode.
  * `presupuestos`: suggested budget weights per type (`PORC_SUGERIDO_DEFAULT`).
* **Queries & export:** Full CRUD for transactions and catalogs, `movimientos_dataframe()` (Pandas), and `exportar_excel()` (OpenPyXL generating `ANUALIZADO` and `MOVIMIENTOS` sheets).

### 2. `motor.py` — Financial Logic, Validation & Indicators

Consumes `RepositorioFinanciero` via dependency injection, with zero direct SQL or Tkinter dependencies.

* **Validation & formatting:** `validar_movimiento()`, `parsear_importe()` (supports shorthand like `"45k"`, `"45 mil"`, `"1.5 millones"`), `fmt_moneda()`, and `fmt_pct()`.
* **Financial engine (`MotorFinanciero`):**
  * `registrar_operacion()`: enforces business rules prior to persistence.
  * `calcular_mes()`: computes opening balance, inflows, outflows, net cash flow, ending balance, payment-method summary and percentage breakdown, actual vs. suggested cash flow, budget alerts, and category cross-tabs.
  * `calcular_anio_completo()`: chains all 12 months (`ENERO`–`DICIEMBRE`) and builds the consolidated `ANUALIZADO` summary.
  * `responder_consulta()`: produces structured text summaries and budget alerts for on-demand queries.

### 3. `agente.py` — Voice, Transcription & AI Agent

Handles multimodal input without any direct coupling to Tkinter or SQLite.

* **Audio & Speech-to-Text:** `GrabadorVoz` (`16000 Hz` mono capture via `sounddevice`, `numpy`, and `scipy`), audio normalization via `buscar_ffmpeg()`, `convertir_a_wav()`, and `consolidar_audios()`, and Whisper transcription via `transcribir_audio_con_idioma()` (`--output_format json`) supporting 9 language modes (`Automático`, `Español`, `Inglés`, `Portugués`, `Francés`, `Alemán`, `Italiano`, `Japonés`, `Chino simplificado`).
* **LLM routing (`ClienteIA`):** Prioritizes OpenCode CLI (`opencode/deepseek-v4.1-flash-free`) with quota-limit detection and automatic fallback to local Ollama (`http://localhost:11434`, `ollama/qwen2.5:3b`).
* **Financial NLU (`AgenteFinancieroIA`):** `interpretar_mensaje()` and `procesar_audio()` classify intent (`registro`, `consulta`, or `aclaracion`), extract multiple operations per utterance, flag ambiguities, refine categories from context, and include a deterministic local fallback (`_fallback_local`).

### 4. `app.py` — Tkinter Master Menu UI

Desktop GUI (`MenuMaestroGPSApp`) featuring a left navigation sidebar, global year/month and live 8-language switcher (`UI_LANGUAGES` with CJK Matplotlib font support), and persistent KPI bar (`SALDO INICIAL`, `ENTRADAS`, `SALIDAS`, `FLUJO NETO`, `SALDO FINAL`).

1. **Inicio · Menú Maestro:** Quick-launch module cards and active budget deviation alerts.
2. **Análisis y Gráficos:** 10 Matplotlib dark-themed chart views paired with synchronized tables (`Saldos y Movimientos`, `Flujo de Caja Resumido`, `Distribución %`, `Resumen por Medios de Pago`, 5 type breakdowns, and `Anualizado`).
3. **Agente IA (Voz y Chat):** Microphone recording, audio file upload, natural-language chat for logging or querying, and an editable staging table (plus optional auto-save).
4. **Registrar / Editar:** Manual transaction form with calendar picker and budget health breakdown.
5. **Historial de Movimientos:** Live search, type filter, double-click editing, and deletion.
6. **Catálogos y Presupuesto:** Local management of categories, payment methods, and monthly opening balances.

## Requirements & Installation

1. **Python 3.10+** (with standard-library `sqlite3` and `tkinter`).
2. **FFmpeg** installed on the system (required to convert compressed voice notes such as `.ogg`, `.opus`, `.mp3`, or `.m4a`).
3. **Optional AI backend:** OpenCode CLI or Ollama running at `http://localhost:11434` (falls back automatically to local rule-based parsing if unavailable).
4. Install Python dependencies from the project directory:

```powershell
pip install -r requirements.txt
```

Packages listed in `requirements.txt`:

* `matplotlib>=3.8.0`
* `numpy>=1.26.0`
* `openai-whisper>=20231117`
* `openpyxl>=3.1.2`
* `pandas>=2.2.0`
* `scipy>=1.12.0`
* `sounddevice>=0.4.6`
* `tkcalendar>=1.6.1`

## Usage

### Launch the GUI (Master Menu)

```powershell
python app.py
```

### Programmatic Usage

#### Log transactions and query cash flow (`datos.py` & `motor.py`)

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
    descripcion="City transport",
)

print(motor.responder_consulta(anio=2026, mes="DICIEMBRE"))
```

#### Parse natural-language input (`agente.py`)

```python
from datos import RepositorioFinanciero
from motor import MotorFinanciero
from agente import AgenteFinancieroIA

repo = RepositorioFinanciero()
motor = MotorFinanciero(repo)
agente = AgenteFinancieroIA()

result, warning = agente.interpretar_mensaje(
    "Yesterday I paid 42,000 COP for dinner delivery via Daviplata",
    cats_db=repo.obtener_categorias(),
    mps_db=repo.obtener_medios_pago(),
)

for mv in result["movimientos"]:
    motor.registrar_operacion(**mv)
```

