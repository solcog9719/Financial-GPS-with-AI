# Financial GPS with AI

[English](README.md) | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

Ein modulares System zur Verwaltung persönlicher Finanzen und Cashflow-Kontrolle in Python, unterstützt durch einen **multimodalen KI-Agenten** für **Sprachnotizen** und **Tastatureingabe**.

## Projektzweck

**Financial GPS with AI** verbindet strukturierte persönliche Buchführung und Cashflow-Steuerung (Buchungsklassifizierung, Nachverfolgung über Zahlungsmittel, Budgetregeln und Finanzkennzahlen) mit einer Tkinter-Desktop-Oberfläche und einem Konversationsagenten für müheloses Buchen und Analysieren.

## Hauptfunktionen

* **Cashflow- & Budgetkontrolle:** Klassifiziert Buchungen in fünf Kernmodulen (`INGRESOS`, `COSTO DE VIDA`, `COSTOS NO ESENCIALES`, `AHORRO`, `DEUDA`), verkettet monatliche Anfangssalden (`AUTO` / `MANUAL`), überwacht die empfohlene `50/30/5/15`-Regel und meldet Budgetabweichungen.
* **Nachverfolgung nach Zahlungsmittel:** Erfasst Einnahmen, Ausgaben und Nettofluss je Konto oder Zahlungsmittel (`Nequi`, `Bancolombia`, `Daviplata`, `Mercado pago`, `Paypal`, `Binance`, `Efectivo`, `BBVA`, `Rappi Pay`, `AV. VILLAS` sowie eigene Methoden).
* **Multimodaler KI-Agent (Sprache & Tastatur):** Nimmt Mikrofon-Audio auf oder importiert Audiodateien (`.ogg`, `.opus`, `.mp3`, `.wav`, `.m4a`, `.flac`, `.webm`, `.aac`, `.wma`), transkribiert mehrsprachig mit Whisper und extrahiert Beträge, Daten, Kategorien und Zahlungsmittel samt Rückfrage bei Unklarheiten.
* **Mehrsprachige Desktop-Oberfläche (8 Sprachen):** Live-Sprachumschalter in der Seitenleiste (`Español`, `English`, `Português`, `Français`, `Deutsch`, `Italiano`, `日本語`, `简体中文`), lokal gespeichert in `.ui_prefs.json`, mit CJK-Schriftunterstützung in Matplotlib-Diagrammen.
* **Abfragen & Berichte auf Abruf:** Periodenübersichten, Jahresauswertungen, 10 interaktive Matplotlib-Ansichten, synchronisierte Tabellen, Pandas DataFrames und Excel-Export (`.xlsx`).

## Projektstruktur

```text
GITHUB/
├── app.py             # Tkinter-GUI (Hauptmenü mit 6 Modulen)
├── agente.py          # Sprachaufnahme, Whisper-Transkription, LLM-Routing & Finanz-NLU
├── motor.py           # Geschäftslogik, Validierung, Kennzahlen & Abfragen
├── datos.py           # SQLite-Persistenz (financial_gps.db), Kataloge & Excel-Export
├── requirements.txt   # Python-Abhängigkeiten
├── README.md          # Dokumentation (English)
├── README.es.md       # Dokumentation (Español)
├── README.pt.md       # Dokumentation (Português)
├── README.fr.md       # Dokumentation (Français)
├── README.de.md       # Dokumentation (Deutsch)
├── README.it.md       # Dokumentation (Italiano)
├── README.ja.md       # Dokumentation (日本語)
└── README.zh.md       # Dokumentation (简体中文)
```

> Beim ersten Start legt `datos.py` automatisch die lokale SQLite-Datenbank `financial_gps.db` im Projektordner an.

## Systemarchitektur

Die Anwendung trennt Benutzeroberfläche, Finanzlogik, Datenhaltung und KI-/Sprachverarbeitung sauber in entkoppelte Schichten:

```mermaid
flowchart LR
    U["Benutzer (Sprache / Tastatur)"] --> APP["app.py - MenuMaestroGPSApp"]
    APP --> AG["agente.py - AgenteFinancieroIA"]
    APP --> MO["motor.py - MotorFinanciero"]
    APP --> DA["datos.py - RepositorioFinanciero"]
    AG -->|"Sprache -> Text"| WH["Whisper + FFmpeg"]
    AG -->|"NLU JSON"| LLM["ClienteIA (OpenCode / Ollama / Lokaler Fallback)"]
    AG -->|"parsear_importe()"| MO
    MO -->|"Abfragen & Buchungen"| DA
    DA --> DB[("financial_gps.db (SQLite)")]
    DA --> EX["Pandas DataFrame / Excel (.xlsx)"]
```

### 1. `datos.py` — Persistenz, Kataloge & Export

Eigenständige Persistenzschicht ohne Abhängigkeiten zu Tkinter oder KI-Modulen.

* **SQLite-Tabellen in `RepositorioFinanciero`:**
  * `movimientos`: `id`, `anio`, `mes`, `fecha`, `tipo`, `concepto`, `descripcion`, `importe`, `medio_pago`, `created_at`.
  * `categorias`: bearbeitbarer Kategorienkatalog je Buchungstyp.
  * `medios_pago`: bearbeitbarer Katalog der Konten und Zahlungsmittel.
  * `config_saldos`: Anfangssaldo je `(anio, mes)` im Modus `AUTO` oder `MANUAL`.
  * `presupuestos`: empfohlene Budgetanteile je Typ (`PORC_SUGERIDO_DEFAULT`).
* **Abfragen & Export:** Vollständiges CRUD, `movimientos_dataframe()` (Pandas) und `exportar_excel()` (OpenPyXL mit den Blättern `ANUALIZADO` und `MOVIMIENTOS`).

### 2. `motor.py` — Finanzlogik, Validierung & Kennzahlen

Nutzt `RepositorioFinanciero` per Dependency Injection, ohne direktes SQL oder Tkinter.

* **Validierung & Formatierung:** `validar_movimiento()`, `parsear_importe()` (unterstützt Kurzformen wie `"45k"`, `"45 mil"`, `"1.5 millones"`), `fmt_moneda()` und `fmt_pct()`.
* **Finanz-Engine (`MotorFinanciero`):**
  * `registrar_operacion()`: prüft Geschäftsregeln vor dem Speichern.
  * `calcular_mes()`: berechnet Anfangssaldo, Einnahmen, Ausgaben, Nettofluss, Endsaldo, Zahlungsmittelübersicht, Ist- vs. Soll-Cashflow, Budgetwarnungen und Kategorienkreuztabellen.
  * `calcular_anio_completo()`: verkettet alle 12 Monate (`ENERO`–`DICIEMBRE`) und erstellt `ANUALIZADO`.
  * `responder_consulta()`: erstellt strukturierte Textauswertungen und Warnungen.

### 3. `agente.py` — Sprache, Transkription & KI-Agent

Verarbeitet multimodale Eingaben ohne direkte Kopplung an Tkinter oder SQLite.

* **Audio & Speech-to-Text:** `GrabadorVoz` (`16000 Hz` Mono über `sounddevice`, `numpy` und `scipy`), Audionormalisierung via `buscar_ffmpeg()`, `convertir_a_wav()` und `consolidar_audios()` sowie Whisper-Transkription via `transcribir_audio_con_idioma()` (`--output_format json`) in 9 Sprachmodi (`Automático`, `Español`, `Inglés`, `Portugués`, `Francés`, `Alemán`, `Italiano`, `Japonés`, `Chino simplificado`).
* **LLM-Routing (`ClienteIA`):** Priorisiert OpenCode CLI (`opencode/deepseek-v4.1-flash-free`) mit Kontingentprüfung und automatischem Fallback auf lokales Ollama (`http://localhost:11434`, `ollama/qwen2.5:3b`).
* **Finanz-NLU (`AgenteFinancieroIA`):** `interpretar_mensaje()` und `procesar_audio()` erkennen die Absicht (`registro`, `consulta` oder `aclaracion`), extrahieren mehrere Buchungen pro Eingabe, markieren Unklarheiten und bieten einen lokalen Fallback (`_fallback_local`).

### 4. `app.py` — Tkinter-Hauptmenü-Oberfläche

Desktop-GUI (`MenuMaestroGPSApp`) mit linker Navigationsleiste, globalem Jahr/Monat- und Live-8-Sprachen-Umschalter (`UI_LANGUAGES` mit CJK-Matplotlib-Unterstützung) sowie permanenter KPI-Leiste (`SALDO INICIAL`, `ENTRADAS`, `SALIDAS`, `FLUJO NETO`, `SALDO FINAL`).

1. **Inicio · Menú Maestro:** Schnellstart-Karten und aktive Budgetwarnungen.
2. **Análisis y Gráficos:** 10 dunkle Matplotlib-Diagrammansichten mit synchronisierten Tabellen (`Saldos y Movimientos`, `Flujo de Caja Resumido`, `Distribución %`, `Resumen por Medios de Pago`, 5 Typenaufschlüsselungen und `Anualizado`).
3. **Agente IA (Voz y Chat):** Mikrofonaufnahme, Audio-Upload, Chat in natürlicher Sprache sowie bearbeitbare Vorschautabelle (plus optionales Auto-Speichern).
4. **Registrar / Editar:** Manuelles Buchungsformular mit Kalender und Budget-Status.
5. **Historial de Movimientos:** Live-Suche, Typfilter, Doppelklick-Bearbeitung und Löschung.
6. **Catálogos y Presupuesto:** Lokale Verwaltung von Kategorien, Zahlungsmitteln und Anfangssalden.

## Voraussetzungen & Installation

1. **Python 3.10+** (`sqlite3` und `tkinter` in der Standardbibliothek).
2. **FFmpeg** auf dem System installiert (erforderlich zur Konvertierung komprimierter Sprachnotizen wie `.ogg`, `.opus`, `.mp3` oder `.m4a`).
3. **Optionales KI-Backend:** OpenCode CLI oder lokales Ollama unter `http://localhost:11434` (automatischer Fallback auf regelbasiertes Parsing).
4. Python-Abhängigkeiten im Projektordner installieren:

```powershell
pip install -r requirements.txt
```

Pakete in `requirements.txt`:

* `matplotlib>=3.8.0`
* `numpy>=1.26.0`
* `openai-whisper>=20231117`
* `openpyxl>=3.1.2`
* `pandas>=2.2.0`
* `scipy>=1.12.0`
* `sounddevice>=0.4.6`
* `tkcalendar>=1.6.1`

## Verwendung

### GUI starten (Hauptmenü)

```powershell
python app.py
```

### Programmatische Nutzung

#### Buchungen erfassen und Cashflow abfragen (`datos.py` & `motor.py`)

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
    descripcion="Stadtverkehr",
)

print(motor.responder_consulta(anio=2026, mes="DICIEMBRE"))
```

#### Natürliche Sprache parsen (`agente.py`)

```python
from datos import RepositorioFinanciero
from motor import MotorFinanciero
from agente import AgenteFinancieroIA

repo = RepositorioFinanciero()
motor = MotorFinanciero(repo)
agente = AgenteFinancieroIA()

result, warning = agente.interpretar_mensaje(
    "Gestern habe ich 42.000 COP für Abendessen per Daviplata bezahlt",
    cats_db=repo.obtener_categorias(),
    mps_db=repo.obtener_medios_pago(),
)

for mv in result["movimientos"]:
    motor.registrar_operacion(**mv)
```
