# Financial GPS with AI

[English](README.md) | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

Pythonで構築されたモジュラー式の個人資産管理・キャッシュフロー管理システム。**音声メモ**および**キーボード入力**に対応した**マルチモーダルAIエージェント**を搭載しています。

## プロジェクトの目的

**Financial GPS with AI** は、体系的な個人会計・キャッシュフロー管理（取引分類、支払方法別の追跡、予算ルール、財務健全性指標）とTkinterデスクトップUI・対話型AIエージェントを統合し、日々の収支記録やオンデマンド分析をスムーズに行えるようにします。

## 主な機能

* **キャッシュフロー・予算管理：** 取引を5つの基本区分（`INGRESOS`、`COSTO DE VIDA`、`COSTOS NO ESENCIALES`、`AHORRO`、`DEUDA`）に分類し、月次期首残高の自動/手動引き継ぎ（`AUTO` / `MANUAL`）、推奨予算比率（`50/30/5/15`）の追跡、予算超過アラートを行います。
* **支払方法別の追跡：** 口座や決済手段（`Nequi`、`Bancolombia`、`Daviplata`、`Mercado pago`、`Paypal`、`Binance`、`Efectivo`、`BBVA`、`Rappi Pay`、`AV. VILLAS` およびカスタム手段）ごとに収入・支出・純キャッシュフローを管理します。
* **マルチモーダルAIエージェント（音声・キーボード）：** マイク録音または音声ファイル（`.ogg`、`.opus`、`.mp3`、`.wav`、`.m4a`、`.flac`、`.webm`、`.aac`、`.wma`）を読み込み、Whisperで多言語文字起こしを行い、金額・日付・カテゴリ・支払方法を抽出して曖昧さがあれば保存前に確認します。
* **多言語デスクトップUI（8言語対応）：** サイドバーのライブ言語切替（`Español`、`English`、`Português`、`Français`、`Deutsch`、`Italiano`、`日本語`、`简体中文`）を `.ui_prefs.json` に保存し、MatplotlibグラフのCJKフォント表示にも対応しています。
* **オンデマンド照会・レポート：** 期間集計、年間ダッシュボード、10種類のインタラクティブMatplotlibビュー、連動データテーブル、Pandas DataFrame、Excel（`.xlsx`）エクスポートを提供します。

## プロジェクト構成

```text
GITHUB/
├── app.py             # Tkinter GUI（6モジュール統合マスターメニュー）
├── agente.py          # 音声収録・Whisper文字起こし・LLMルーティング・金融NLU
├── motor.py           # ビジネスロジック・検証・財務指標・照会
├── datos.py           # SQLite永続化（financial_gps.db）・マスタ管理・Excel出力
├── requirements.txt   # Python依存パッケージ
├── README.md          # ドキュメント (English)
├── README.es.md       # ドキュメント (Español)
├── README.pt.md       # ドキュメント (Português)
├── README.fr.md       # ドキュメント (Français)
├── README.de.md       # ドキュメント (Deutsch)
├── README.it.md       # ドキュメント (Italiano)
├── README.ja.md       # ドキュメント (日本語)
└── README.zh.md       # ドキュメント (简体中文)
```

> 初回起動時、`datos.py` がプロジェクトフォルダ内にローカルSQLiteデータベース `financial_gps.db` を自動作成します。

## システムアーキテクチャ

UI、財務ビジネスロジック、データ永続化、AI/音声処理を疎結合のレイヤーに分離しています：

```mermaid
flowchart LR
    U["ユーザー (音声 / キーボード)"] --> APP["app.py - MenuMaestroGPSApp"]
    APP --> AG["agente.py - AgenteFinancieroIA"]
    APP --> MO["motor.py - MotorFinanciero"]
    APP --> DA["datos.py - RepositorioFinanciero"]
    AG -->|"音声 -> テキスト"| WH["Whisper + FFmpeg"]
    AG -->|"NLU JSON"| LLM["ClienteIA (OpenCode / Ollama / ローカルフォールバック)"]
    AG -->|"parsear_importe()"| MO
    MO -->|"照会・登録"| DA
    DA --> DB[("financial_gps.db (SQLite)")]
    DA --> EX["Pandas DataFrame / Excel (.xlsx)"]
```

### 1. `datos.py` — 永続化・カタログ・エクスポート

TkinterやAIモジュールに依存しない独立した永続化レイヤーです。

* **`RepositorioFinanciero` が管理するSQLiteテーブル：**
  * `movimientos`: `id`, `anio`, `mes`, `fecha`, `tipo`, `concepto`, `descripcion`, `importe`, `medio_pago`, `created_at`
  * `categorias`: 区分ごとの編集可能なカテゴリ一覧
  * `medios_pago`: 口座・支払方法の編集可能な一覧
  * `config_saldos`: `(anio, mes)` ごとの期首残高設定（`AUTO` または `MANUAL`）
  * `presupuestos`: 区分ごとの推奨予算比率（`PORC_SUGERIDO_DEFAULT`）
* **照会・エクスポート：** 取引およびカタログの完全CRUD、`movimientos_dataframe()`（Pandas）、`exportar_excel()`（`ANUALIZADO` と `MOVIMIENTOS` シートを含むOpenPyXL出力）。

### 2. `motor.py` — 財務ロジック・検証・指標

依存性注入により `RepositorioFinanciero` を利用し、直接SQLやTkinterには依存しません。

* **検証とフォーマット：** `validar_movimiento()`、`parsear_importe()`（`"45k"`、`"45 mil"`、`"1.5 millones"` などの短縮表記に対応）、`fmt_moneda()`、`fmt_pct()`。
* **財務エンジン (`MotorFinanciero`)：**
  * `registrar_operacion()`: 保存前にビジネスルールを検証。
  * `calcular_mes()`: 期首残高、収入、支出、純キャッシュフロー、期末残高、支払方法別集計と構成比、実績 vs 目標キャッシュフロー、予算アラート、カテゴリ別クロス集計を算出。
  * `calcular_anio_completo()`: 12か月（`ENERO`–`DICIEMBRE`）を連結し、年間統合 `ANUALIZADO` を生成。
  * `responder_consulta()`: オンデマンド照会向けの構造化テキスト要約と予算アラートを生成。

### 3. `agente.py` — 音声・文字起こし・AIエージェント

TkinterやSQLiteに直接結合せずマルチモーダル入力を処理します。

* **音声・音声認識：** `GrabadorVoz`（`sounddevice`、`numpy`、`scipy` による `16000 Hz` モノラル録音）、`buscar_ffmpeg()`・`convertir_a_wav()`・`consolidar_audios()` による音声変換、および `transcribir_audio_con_idioma()`（Whisper `--output_format json`、9言語モード `Automático`, `Español`, `Inglés`, `Portugués`, `Francés`, `Alemán`, `Italiano`, `Japonés`, `Chino simplificado` 対応）。
* **LLMルーティング (`ClienteIA`)：** OpenCode CLI（`opencode/deepseek-v4.1-flash-free`）を優先し、クォータ上限検出時はローカルOllama（`http://localhost:11434`, `ollama/qwen2.5:3b`）へ自動フォールバックします。
* **金融NLU (`AgenteFinancieroIA`)：** `interpretar_mensaje()` と `procesar_audio()` が意図（`registro`、`consulta`、`aclaracion`）を判定し、1発話から複数取引を抽出・曖昧さを検出し、ローカルルールベースのフォールバック（`_fallback_local`）も備えています。

### 4. `app.py` — Tkinter マスターメニュー UI

左ナビゲーションバー、グローバル年/月およびライブ8言語セレクタ（`UI_LANGUAGES`、MatplotlibのCJKフォント対応）、常設KPIバー（`SALDO INICIAL`、`ENTRADAS`、`SALIDAS`、`FLUJO NETO`、`SALDO FINAL`）を備えたデスクトップGUI（`MenuMaestroGPSApp`）です。

1. **Inicio · Menú Maestro：** クイックアクセスカードと現在の予算超過アラート。
2. **Análisis y Gráficos：** 連動テーブル付きダークテーマMatplotlibグラフ10種（`Saldos y Movimientos`、`Flujo de Caja Resumido`、`Distribución %`、`Resumen por Medios de Pago`、5区分明細、`Anualizado`）。
3. **Agente IA (Voz y Chat)：** マイク録音、音声ファイルアップロード、自然言語チャット、保存前の編集可能プレビュー表（任意で自動保存）。
4. **Registrar / Editar：** カレンダー付き手入力フォームと予算達成度表示。
5. **Historial de Movimientos：** リアルタイム検索、区分フィルタ、ダブルクリック編集、削除。
6. **Catálogos y Presupuesto：** カテゴリ・支払方法・月次期首残高のローカル管理。

## 動作要件とインストール

1. **Python 3.10+**（標準ライブラリの `sqlite3` および `tkinter` を含む）
2. **FFmpeg** がシステムにインストールされていること（`.ogg`、`.opus`、`.mp3`、`.m4a` などの圧縮音声変換に必要）
3. **任意のAIバックエンド：** OpenCode CLI または `http://localhost:11434` で稼働中のOllama（未接続時はローカル解析に自動切替）
4. プロジェクトフォルダで依存関係をインストール：

```powershell
pip install -r requirements.txt
```

`requirements.txt` に含まれるパッケージ：

* `matplotlib>=3.8.0`
* `numpy>=1.26.0`
* `openai-whisper>=20231117`
* `openpyxl>=3.1.2`
* `pandas>=2.2.0`
* `scipy>=1.12.0`
* `sounddevice>=0.4.6`
* `tkcalendar>=1.6.1`

## 使い方

### GUIを起動（マスターメニュー）

```powershell
python app.py
```

### プログラムからの利用

#### 取引の登録とキャッシュフロー照会 (`datos.py` & `motor.py`)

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
    descripcion="市内交通費",
)

print(motor.responder_consulta(anio=2026, mes="DICIEMBRE"))
```

#### 自然言語入力の解析 (`agente.py`)

```python
from datos import RepositorioFinanciero
from motor import MotorFinanciero
from agente import AgenteFinancieroIA

repo = RepositorioFinanciero()
motor = MotorFinanciero(repo)
agente = AgenteFinancieroIA()

result, warning = agente.interpretar_mensaje(
    "昨日Daviplataで夕食デリバリーに42,000 COP払った",
    cats_db=repo.obtener_categorias(),
    mps_db=repo.obtener_medios_pago(),
)

for mv in result["movimientos"]:
    motor.registrar_operacion(**mv)
```
