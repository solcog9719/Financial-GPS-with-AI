# Financial GPS with AI

[English](README.md) | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

Sistema modulare per la gestione delle finanze personali e il controllo del flusso di cassa in Python, potenziato da un **agente di intelligenza artificiale multimodale** capace di operare tramite **note vocali** e **tastiera**.

## Scopo del progetto

**Financial GPS with AI** unisce la contabilità personale strutturata e il controllo del flusso di cassa (classificazione dei movimenti, tracciabilità per metodo di pagamento, regole di budget e metriche di salute finanziaria) con un'interfaccia desktop Tkinter e un agente conversazionale per registrare operazioni e consultare analisi senza attrito.

## Funzionalità principali

* **Controllo di flusso di cassa e budget:** Classifica i movimenti in cinque moduli (`INGRESOS`, `COSTO DE VIDA`, `COSTOS NO ESENCIALES`, `AHORRO`, `DEUDA`), concatena i saldi iniziali mensili (`AUTO` / `MANUAL`), monitora la regola suggerita (`50/30/5/15`) e segnala gli scostamenti.
* **Tracciabilità per metodi di pagamento:** Monitora entrate, uscite e flusso netto per conto o metodo (`Nequi`, `Bancolombia`, `Daviplata`, `Mercado pago`, `Paypal`, `Binance`, `Efectivo`, `BBVA`, `Rappi Pay`, `AV. VILLAS` e personalizzati).
* **Agente IA multimodale (voce e tastiera):** Registra dal microfono o importa file audio (`.ogg`, `.opus`, `.mp3`, `.wav`, `.m4a`, `.flac`, `.webm`, `.aac`, `.wma`), trascrive il parlato in più lingue con Whisper ed estrae importi, date, categorie e metodi di pagamento verificando eventuali ambiguità prima di salvare.
* **Interfaccia desktop multilingua (8 lingue):** Selettore della lingua in tempo reale nella barra laterale (`Español`, `English`, `Português`, `Français`, `Deutsch`, `Italiano`, `日本語`, `简体中文`) salvato localmente in `.ui_prefs.json`, con supporto dei caratteri CJK nei grafici Matplotlib.
* **Query e reportistica su richiesta:** Riepiloghi periodici, cruscotti annualizzati, 10 viste grafiche Matplotlib, tabelle sincronizzate, DataFrame Pandas ed esportazione Excel (`.xlsx`).

## Struttura del progetto

```text
GITHUB/
├── app.py             # GUI Tkinter (Menu Principale con 6 moduli)
├── agente.py          # Cattura vocale, trascrizione Whisper, routing LLM e NLU finanziario
├── motor.py           # Logica di business, validazione, indicatori e query
├── datos.py           # Persistenza SQLite (financial_gps.db), cataloghi ed export Excel
├── requirements.txt   # Dipendenze Python
├── README.md          # Documentazione (English)
├── README.es.md       # Documentazione (Español)
├── README.pt.md       # Documentazione (Português)
├── README.fr.md       # Documentazione (Français)
├── README.de.md       # Documentazione (Deutsch)
├── README.it.md       # Documentazione (Italiano)
├── README.ja.md       # Documentazione (日本語)
└── README.zh.md       # Documentazione (简体中文)
```

> Al primo avvio, `datos.py` inizializza automaticamente il database SQLite locale `financial_gps.db` nella cartella del progetto.

## Architettura del sistema

Il codice separa interfaccia grafica, logica finanziaria, persistenza dei dati ed elaborazione IA/vocale in livelli disaccoppiati:

```mermaid
flowchart LR
    U["Utente (Voce / Tastiera)"] --> APP["app.py - MenuMaestroGPSApp"]
    APP --> AG["agente.py - AgenteFinancieroIA"]
    APP --> MO["motor.py - MotorFinanciero"]
    APP --> DA["datos.py - RepositorioFinanciero"]
    AG -->|"Voce -> Testo"| WH["Whisper + FFmpeg"]
    AG -->|"NLU JSON"| LLM["ClienteIA (OpenCode / Ollama / Fallback locale)"]
    AG -->|"parsear_importe()"| MO
    MO -->|"Query e registrazioni"| DA
    DA --> DB[("financial_gps.db (SQLite)")]
    DA --> EX["Pandas DataFrame / Excel (.xlsx)"]
```

### 1. `datos.py` — Persistenza, Cataloghi ed Export

Livello di persistenza autonomo senza dipendenze da Tkinter o dai moduli IA.

* **Tabelle SQLite gestite da `RepositorioFinanciero`:**
  * `movimientos`: `id`, `anio`, `mes`, `fecha`, `tipo`, `concepto`, `descripcion`, `importe`, `medio_pago`, `created_at`.
  * `categorias`: catalogo modificabile per tipo di movimento.
  * `medios_pago`: catalogo modificabile di conti e metodi di pagamento.
  * `config_saldos`: saldo iniziale per `(anio, mes)` in modalità `AUTO` o `MANUAL`.
  * `presupuestos`: pesi di budget suggeriti per tipo (`PORC_SUGERIDO_DEFAULT`).
* **Query ed export:** CRUD completo per movimenti e cataloghi, `movimientos_dataframe()` (Pandas) ed `exportar_excel()` (OpenPyXL con fogli `ANUALIZADO` e `MOVIMIENTOS`).

### 2. `motor.py` — Logica Finanziaria, Validazione e Indicatori

Consuma `RepositorioFinanciero` tramite dependency injection, senza SQL diretto né Tkinter.

* **Validazione e formattazione:** `validar_movimiento()`, `parsear_importe()` (supporta abbreviazioni come `"45k"`, `"45 mil"`, `"1.5 millones"`), `fmt_moneda()` e `fmt_pct()`.
* **Motore finanziario (`MotorFinanciero`):**
  * `registrar_operacion()`: applica le regole di business prima del salvataggio.
  * `calcular_mes()`: calcola saldo iniziale, entrate, uscite, flusso netto, saldo finale, riepilogo per metodo di pagamento, flusso reale vs. target, avvisi di budget e dettaglio per categoria.
  * `calcular_anio_completo()`: concatena i 12 mesi (`ENERO`–`DICIEMBRE`) e genera il riepilogo `ANUALIZADO`.
  * `responder_consulta()`: genera riepiloghi testuali e avvisi di budget su richiesta.

### 3. `agente.py` — Voce, Trascrizione e Agente IA

Gestisce input multimodali senza accoppiamento diretto con Tkinter o SQLite.

* **Audio e Speech-to-Text:** `GrabadorVoz` (cattura mono a `16000 Hz` con `sounddevice`, `numpy` e `scipy`), normalizzazione tramite `buscar_ffmpeg()`, `convertir_a_wav()` e `consolidar_audios()`, e trascrizione Whisper via `transcribir_audio_con_idioma()` (`--output_format json`) in 9 modalità (`Automático`, `Español`, `Inglés`, `Portugués`, `Francés`, `Alemán`, `Italiano`, `Japonés`, `Chino simplificado`).
* **Routing LLM (`ClienteIA`):** Dà priorità a OpenCode CLI (`opencode/deepseek-v4.1-flash-free`) con rilevamento dei limiti di quota e fallback automatico su Ollama locale (`http://localhost:11434`, `ollama/qwen2.5:3b`).
* **NLU finanziario (`AgenteFinancieroIA`):** `interpretar_mensaje()` e `procesar_audio()` classificano l'intento (`registro`, `consulta` o `aclaracion`), estraggono più operazioni per frase, segnalano ambiguità e includono un fallback locale deterministico (`_fallback_local`).

### 4. `app.py` — Interfaccia Menu Principale Tkinter

GUI desktop (`MenuMaestroGPSApp`) con barra laterale di navigazione, selettore globale anno/mese e lingua in tempo reale (`UI_LANGUAGES`: 8 lingue con supporto CJK in Matplotlib) e barra KPI permanente (`SALDO INICIAL`, `ENTRADAS`, `SALIDAS`, `FLUJO NETO`, `SALDO FINAL`).

1. **Inicio · Menú Maestro:** schede di accesso rapido e avvisi attivi di scostamento dal budget.
2. **Análisis y Gráficos:** 10 viste grafiche Matplotlib in tema scuro abbinate a tabelle sincronizzate (`Saldos y Movimientos`, `Flujo de Caja Resumido`, `Distribución %`, `Resumen por Medios de Pago`, 5 dettagli per tipo e `Anualizado`).
3. **Agente IA (Voz y Chat):** registrazione microfono, caricamento audio, chat in linguaggio naturale e tabella di anteprima modificabile (con salvataggio automatico opzionale).
4. **Registrar / Editar:** modulo manuale con calendario e stato del budget.
5. **Historial de Movimientos:** ricerca dal vivo, filtro per tipo, modifica con doppio clic ed eliminazione.
6. **Catálogos y Presupuesto:** gestione locale di categorie, metodi di pagamento e saldi iniziali mensili.

## Requisiti e installazione

1. **Python 3.10+** (`sqlite3` e `tkinter` nella libreria standard).
2. **FFmpeg** installato nel sistema (necessario per convertire note vocali compresse come `.ogg`, `.opus`, `.mp3` o `.m4a`).
3. **Backend IA opzionale:** OpenCode CLI o Ollama attivo su `http://localhost:11434` (altrimenti ripiega sul parser locale basato su regole).
4. Installa le dipendenze Python dalla cartella del progetto:

```powershell
pip install -r requirements.txt
```

Pacchetti in `requirements.txt`:

* `matplotlib>=3.8.0`
* `numpy>=1.26.0`
* `openai-whisper>=20231117`
* `openpyxl>=3.1.2`
* `pandas>=2.2.0`
* `scipy>=1.12.0`
* `sounddevice>=0.4.6`
* `tkcalendar>=1.6.1`

## Utilizzo

### Avviare la GUI (Menu Principale)

```powershell
python app.py
```

### Utilizzo programmatico

#### Registrare movimenti e consultare il flusso di cassa (`datos.py` e `motor.py`)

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
    descripcion="Trasporto urbano",
)

print(motor.responder_consulta(anio=2026, mes="DICIEMBRE"))
```

#### Analizzare input in linguaggio naturale (`agente.py`)

```python
from datos import RepositorioFinanciero
from motor import MotorFinanciero
from agente import AgenteFinancieroIA

repo = RepositorioFinanciero()
motor = MotorFinanciero(repo)
agente = AgenteFinancieroIA()

result, warning = agente.interpretar_mensaje(
    "Ieri ho pagato 42.000 COP per la cena con Daviplata",
    cats_db=repo.obtener_categorias(),
    mps_db=repo.obtener_medios_pago(),
)

for mv in result["movimientos"]:
    motor.registrar_operacion(**mv)
```
