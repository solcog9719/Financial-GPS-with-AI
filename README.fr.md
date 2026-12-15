# Financial GPS with AI

[English](README.md) | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

Système modulaire de gestion des finances personnelles et de suivi de trésorerie en Python, propulsé par un **agent d'intelligence artificielle multimodal** capable d'opérer par **notes vocales** et **saisie clavier**.

## Objectif du projet

**Financial GPS with AI** associe une comptabilité personnelle structurée et un suivi de trésorerie (classification des opérations, traçabilité par moyens de paiement, règles budgétaires et indicateurs de santé financière) à une interface de bureau Tkinter et à un agent conversationnel intelligent pour enregistrer et analyser ses finances sans friction.

## Fonctionnalités principales

* **Suivi de trésorerie et budget :** Classe les opérations en cinq modules (`INGRESOS`, `COSTO DE VIDA`, `COSTOS NO ESENCIALES`, `AHORRO`, `DEUDA`), enchaîne les soldes initiaux mensuels (`AUTO` / `MANUAL`), suit la règle budgétaire suggérée (`50/30/5/15`) et signale les écarts.
* **Traçabilité par moyen de paiement :** Suit les entrées, sorties et flux nets par compte ou moyen de paiement (`Nequi`, `Bancolombia`, `Daviplata`, `Mercado pago`, `Paypal`, `Binance`, `Efectivo`, `BBVA`, `Rappi Pay`, `AV. VILLAS` et moyens personnalisés).
* **Agent IA multimodal (voix et clavier) :** Enregistre au microphone ou importe des fichiers audio (`.ogg`, `.opus`, `.mp3`, `.wav`, `.m4a`, `.flac`, `.webm`, `.aac`, `.wma`), transcrit la parole avec Whisper et extrait montants, dates, catégories et moyens de paiement tout en vérifiant les ambiguïtés avant enregistrement.
* **Interface bureau multilingue (8 langues) :** Sélecteur de langue en direct dans la barre latérale (`Español`, `English`, `Português`, `Français`, `Deutsch`, `Italiano`, `日本語`, `简体中文`) sauvegardé dans `.ui_prefs.json`, avec prise en charge des polices CJK dans Matplotlib.
* **Requêtes et analyses à la demande :** Bilans périodiques, tableaux de bord annualisés, 10 vues graphiques Matplotlib, tableaux synchronisés, DataFrames Pandas et export Excel (`.xlsx`).

## Structure du projet

```text
GITHUB/
├── app.py             # Interface Tkinter (Menu Principal à 6 modules)
├── agente.py          # Capture vocale, transcription Whisper, routage LLM et NLU financier
├── motor.py           # Règles métier, validation, indicateurs financiers et requêtes
├── datos.py           # Persistance SQLite (financial_gps.db), catalogues et export Excel
├── requirements.txt   # Dépendances Python
├── README.md          # Documentation (English)
├── README.es.md       # Documentation (Español)
├── README.pt.md       # Documentation (Português)
├── README.fr.md       # Documentation (Français)
├── README.de.md       # Documentation (Deutsch)
├── README.it.md       # Documentation (Italiano)
├── README.ja.md       # Documentation (日本語)
└── README.zh.md       # Documentation (简体中文)
```

> Au premier lancement, `datos.py` initialise automatiquement la base SQLite locale `financial_gps.db` dans le dossier du projet.

## Architecture du système

Le code sépare l'interface graphique, la logique financière, la persistance des données et le traitement IA/vocal en couches découplées :

```mermaid
flowchart LR
    U["Utilisateur (Voix / Clavier)"] --> APP["app.py - MenuMaestroGPSApp"]
    APP --> AG["agente.py - AgenteFinancieroIA"]
    APP --> MO["motor.py - MotorFinanciero"]
    APP --> DA["datos.py - RepositorioFinanciero"]
    AG -->|"Parole -> Texte"| WH["Whisper + FFmpeg"]
    AG -->|"NLU JSON"| LLM["ClienteIA (OpenCode / Ollama / Secours local)"]
    AG -->|"parsear_importe()"| MO
    MO -->|"Requêtes et écritures"| DA
    DA --> DB[("financial_gps.db (SQLite)")]
    DA --> EX["Pandas DataFrame / Excel (.xlsx)"]
```

### 1. `datos.py` — Persistance, Catalogues et Export

Couche de persistance autonome sans dépendance envers Tkinter ou les modules d'IA.

* **Tables SQLite gérées par `RepositorioFinanciero` :**
  * `movimientos` : `id`, `anio`, `mes`, `fecha`, `tipo`, `concepto`, `descripcion`, `importe`, `medio_pago`, `created_at`.
  * `categorias` : catalogue modifiable de catégories par type d'opération.
  * `medios_pago` : catalogue modifiable de comptes et moyens de paiement.
  * `config_saldos` : solde initial par `(anio, mes)` en mode `AUTO` ou `MANUAL`.
  * `presupuestos` : pondérations budgétaires suggérées (`PORC_SUGERIDO_DEFAULT`).
* **Requêtes et export :** CRUD complet, `movimientos_dataframe()` (Pandas) et `exportar_excel()` (OpenPyXL générant les feuilles `ANUALIZADO` et `MOVIMIENTOS`).

### 2. `motor.py` — Logique Financière, Validation et Indicateurs

Consomme `RepositorioFinanciero` par injection de dépendances, sans SQL direct ni Tkinter.

* **Validation et formatage :** `validar_movimiento()`, `parsear_importe()` (formats courts comme `"45k"`, `"45 mil"` ou `"1.5 millones"`), `fmt_moneda()` et `fmt_pct()`.
* **Moteur financier (`MotorFinanciero`) :**
  * `registrar_operacion()` : applique les règles métier avant l'enregistrement.
  * `calcular_mes()` : calcule solde initial, entrées, sorties, flux net, solde final, résumé par moyen de paiement, flux réel vs cible, alertes budgétaires et ventilation par catégorie.
  * `calcular_anio_completo()` : enchaîne les 12 mois (`ENERO`–`DICIEMBRE`) et consolide `ANUALIZADO`.
  * `responder_consulta()` : produit des synthèses textuelles et alertes budgétaires.

### 3. `agente.py` — Voix, Transcription et Agent IA

Gère l'entrée multimodale sans couplage direct avec Tkinter ou SQLite.

* **Audio et reconnaissance vocale :** `GrabadorVoz` (capture mono `16000 Hz` via `sounddevice`, `numpy` et `scipy`), normalisation via `buscar_ffmpeg()`, `convertir_a_wav()` et `consolidar_audios()`, et transcription Whisper via `transcribir_audio_con_idioma()` (`--output_format json`) sur 9 modes (`Automático`, `Español`, `Inglés`, `Portugués`, `Francés`, `Alemán`, `Italiano`, `Japonés`, `Chino simplificado`).
* **Routage LLM (`ClienteIA`) :** Privilégie OpenCode CLI (`opencode/deepseek-v4.1-flash-free`) avec bascule automatique vers Ollama local (`http://localhost:11434`, `ollama/qwen2.5:3b`).
* **NLU financier (`AgenteFinancieroIA`) :** `interpretar_mensaje()` et `procesar_audio()` identifient l'intention (`registro`, `consulta` ou `aclaracion`), extraient plusieurs opérations par phrase, détectent les ambiguïtés et incluent un secours local (`_fallback_local`).

### 4. `app.py` — Interface Menu Principal Tkinter

Interface bureau (`MenuMaestroGPSApp`) dotée d'une barre latérale, d'un sélecteur global année/mois et de langue en direct (`UI_LANGUAGES` : 8 langues avec support CJK Matplotlib), et d'une barre permanente de KPIs (`SALDO INICIAL`, `ENTRADAS`, `SALIDAS`, `FLUJO NETO`, `SALDO FINAL`).

1. **Inicio · Menú Maestro :** cartes d'accès rapide et alertes budgétaires actives.
2. **Análisis y Gráficos :** 10 graphiques Matplotlib en thème sombre synchronisés avec des tableaux (`Saldos y Movimientos`, `Flujo de Caja Resumido`, `Distribución %`, `Resumen por Medios de Pago`, 5 ventilations par type et `Anualizado`).
3. **Agente IA (Voz y Chat) :** enregistrement micro, import audio, chat en langage naturel et table de prévisualisation éditable (avec enregistrement automatique optionnel).
4. **Registrar / Editar :** formulaire manuel avec sélecteur de date et jauge budgétaire.
5. **Historial de Movimientos :** recherche en direct, filtre par type, édition au double clic et suppression.
6. **Catálogos y Presupuesto :** gestion locale des catégories, moyens de paiement et soldes initiaux.

## Prérequis et installation

1. **Python 3.10+** (`sqlite3` et `tkinter` inclus).
2. **FFmpeg** installé sur le système (requis pour convertir les notes vocales `.ogg`, `.opus`, `.mp3` ou `.m4a`).
3. **Moteur IA optionnel :** OpenCode CLI ou Ollama sur `http://localhost:11434` (bascule automatique sur l'analyseur local sinon).
4. Installer les dépendances Python depuis le dossier du projet :

```powershell
pip install -r requirements.txt
```

Paquets listés dans `requirements.txt` :

* `matplotlib>=3.8.0`
* `numpy>=1.26.0`
* `openai-whisper>=20231117`
* `openpyxl>=3.1.2`
* `pandas>=2.2.0`
* `scipy>=1.12.0`
* `sounddevice>=0.4.6`
* `tkcalendar>=1.6.1`

## Utilisation

### Lancer l'interface graphique

```powershell
python app.py
```

### Utilisation programmatique

#### Enregistrer et interroger la trésorerie (`datos.py` et `motor.py`)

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
    descripcion="Transport urbain",
)

print(motor.responder_consulta(anio=2026, mes="DICIEMBRE"))
```

#### Analyser une phrase en langage naturel (`agente.py`)

```python
from datos import RepositorioFinanciero
from motor import MotorFinanciero
from agente import AgenteFinancieroIA

repo = RepositorioFinanciero()
motor = MotorFinanciero(repo)
agente = AgenteFinancieroIA()

result, warning = agente.interpretar_mensaje(
    "Hier j'ai payé 42 000 COP pour le dîner via Daviplata",
    cats_db=repo.obtener_categorias(),
    mps_db=repo.obtener_medios_pago(),
)

for mv in result["movimientos"]:
    motor.registrar_operacion(**mv)
```
