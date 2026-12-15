# Financial GPS with AI

[English](README.md) | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

基于 Python 构建的模块化个人财务管理与现金流控制系统，由支持**语音备注**和**键盘输入**的**多模态 AI 助手**驱动。

## 项目目标

**Financial GPS with AI** 将结构化的个人记账与现金流管理（交易分类、多支付方式追踪、预算规则与财务健康指标）与 Tkinter 桌面界面和智能对话助手结合，让日常记账与按需财务分析更加轻松高效。

## 核心能力

* **现金流与预算控制：** 将交易划分为五大核心模块（`INGRESOS`、`COSTO DE VIDA`、`COSTOS NO ESENCIALES`、`AHORRO`、`DEUDA`），支持每月期初余额串联（`AUTO` / `MANUAL`），追踪 `50/30/5/15` 建议预算比例并发出超支预警。
* **支付方式追踪：** 按账户或支付方式（`Nequi`、`Bancolombia`、`Daviplata`、`Mercado pago`、`Paypal`、`Binance`、`Efectivo`、`BBVA`、`Rappi Pay`、`AV. VILLAS` 及自定义方式）统计流入、流出与净现金流。
* **多模态 AI 助手（语音与键盘）：** 支持麦克风录音或导入音频文件（`.ogg`、`.opus`、`.mp3`、`.wav`、`.m4a`、`.flac`、`.webm`、`.aac`、`.wma`），使用 Whisper 进行多语言语音转写，结构化提取金额、日期、分类和支付方式，并在保存前校验歧义。
* **多语言桌面界面（8 种语言）：** 侧边栏支持实时切换 8 种语言（`Español`、`English`、`Português`、`Français`、`Deutsch`、`Italiano`、`日本語`、`简体中文`），本地持久化保存至 `.ui_prefs.json`，并在 Matplotlib 图表中内置 CJK 字体支持。
* **按需查询与报表导出：** 提供期间汇总、年度看板、10 种交互式 Matplotlib 图表视图、同步数据表、Pandas DataFrame 及 Excel（`.xlsx`）导出。

## 项目结构

```text
GITHUB/
├── app.py             # Tkinter 图形界面（集成 6 大模块的主控菜单）
├── agente.py          # 语音采集、Whisper 转写、LLM 路由与金融 NLU
├── motor.py           # 业务逻辑、校验规则、财务指标与查询
├── datos.py           # SQLite 持久化（financial_gps.db）、目录管理与 Excel 导出
├── requirements.txt   # Python 依赖清单
├── README.md          # 说明文档 (English)
├── README.es.md       # 说明文档 (Español)
├── README.pt.md       # 说明文档 (Português)
├── README.fr.md       # 说明文档 (Français)
├── README.de.md       # 说明文档 (Deutsch)
├── README.it.md       # 说明文档 (Italiano)
├── README.ja.md       # 说明文档 (日本語)
└── README.zh.md       # 说明文档 (简体中文)
```

> 首次运行时，`datos.py` 会在项目目录内自动初始化本地 SQLite 数据库 `financial_gps.db`。

## 系统架构

代码将界面交互、财务业务逻辑、数据持久化以及 AI/语音处理拆分为彼此解耦的层次：

```mermaid
flowchart LR
    U["用户 (语音 / 键盘)"] --> APP["app.py - MenuMaestroGPSApp"]
    APP --> AG["agente.py - AgenteFinancieroIA"]
    APP --> MO["motor.py - MotorFinanciero"]
    APP --> DA["datos.py - RepositorioFinanciero"]
    AG -->|"语音 -> 文本"| WH["Whisper + FFmpeg"]
    AG -->|"NLU JSON"| LLM["ClienteIA (OpenCode / Ollama / 本地回退)"]
    AG -->|"parsear_importe()"| MO
    MO -->|"查询与写入"| DA
    DA --> DB[("financial_gps.db (SQLite)")]
    DA --> EX["Pandas DataFrame / Excel (.xlsx)"]
```

### 1. `datos.py` — 持久化、分类目录与导出

独立的数据持久层，不依赖 Tkinter 或 AI 模块。

* **`RepositorioFinanciero` 管理的 SQLite 数据表：**
  * `movimientos`：`id`、`anio`、`mes`、`fecha`、`tipo`、`concepto`、`descripcion`、`importe`、`medio_pago`、`created_at`。
  * `categorias`：按交易类型划分的可编辑分类目录。
  * `medios_pago`：可编辑的账户与支付方式目录。
  * `config_saldos`：按 `(anio, mes)` 配置 `AUTO` 或 `MANUAL` 期初余额。
  * `presupuestos`：各类型建议预算权重（`PORC_SUGERIDO_DEFAULT`）。
* **查询与导出：** 提供交易和目录的完整 CRUD、`movimientos_dataframe()`（Pandas）以及 `exportar_excel()`（使用 OpenPyXL 生成 `ANUALIZADO` 与 `MOVIMIENTOS` 工作表）。

### 2. `motor.py` — 财务逻辑、校验与指标计算

通过依赖注入使用 `RepositorioFinanciero`，不直接访问 SQL 或 Tkinter。

* **校验与格式化：** `validar_movimiento()`、`parsear_importe()`（支持 `"45k"`、`"45 mil"`、`"1.5 millones"` 等简写）、`fmt_moneda()` 和 `fmt_pct()`。
* **财务引擎（`MotorFinanciero`）：**
  * `registrar_operacion()`：写入前执行业务规则校验。
  * `calcular_mes()`：计算期初余额、总收入、总支出、净现金流、期末余额、支付方式汇总与占比、实际 vs 建议现金流、预算预警及分类交叉明细。
  * `calcular_anio_completo()`：串联 12 个月（`ENERO`–`DICIEMBRE`）并生成年度汇总 `ANUALIZADO`。
  * `responder_consulta()`：生成按需查询的结构化文本摘要与预算预警。

### 3. `agente.py` — 语音、转写与 AI 助手

处理多模态输入，与 Tkinter 和 SQLite 完全解耦。

* **音频与语音识别：** `GrabadorVoz`（通过 `sounddevice`、`numpy` 和 `scipy` 录制 `16000 Hz` 单声道音频），借助 `buscar_ffmpeg()`、`convertir_a_wav()` 和 `consolidar_audios()` 统一音频格式，并使用 `transcribir_audio_con_idioma()` 调用 Whisper（`--output_format json`）支持 9 种语言模式（`Automático`、`Español`、`Inglés`、`Portugués`、`Francés`、`Alemán`、`Italiano`、`Japonés`、`Chino simplificado`）。
* **LLM 路由（`ClienteIA`）：** 优先使用 OpenCode CLI（`opencode/deepseek-v4.1-flash-free`），检测到配额限制时自动回退至本地 Ollama（`http://localhost:11434`，`ollama/qwen2.5:3b`）。
* **金融 NLU（`AgenteFinancieroIA`）：** `interpretar_mensaje()` 与 `procesar_audio()` 负责意图识别（`registro`、`consulta` 或 `aclaracion`）、单句多笔交易提取、歧义提示及本地规则回退（`_fallback_local`）。

### 4. `app.py` — Tkinter 主控菜单界面

桌面 GUI（`MenuMaestroGPSApp`），配备左侧导航栏、全局年份/月份与实时 8 语言切换器（`UI_LANGUAGES`，Matplotlib 支持 CJK 字体）以及常驻 KPI 指标栏（`SALDO INICIAL`、`ENTRADAS`、`SALIDAS`、`FLUJO NETO`、`SALDO FINAL`）。

1. **Inicio · Menú Maestro：** 快速模块入口卡片与当前预算偏差预警。
2. **Análisis y Gráficos：** 10 种暗色主题 Matplotlib 图表视图及联动表格（`Saldos y Movimientos`、`Flujo de Caja Resumido`、`Distribución %`、`Resumen por Medios de Pago`、5 类分类明细与 `Anualizado`）。
3. **Agente IA (Voz y Chat)：** 麦克风录音、上传音频文件、自然语言对话记账或查询，以及可编辑预览表（支持可选自动保存）。
4. **Registrar / Editar：** 带日历选择器与预算健康诊断的手动记账表单。
5. **Historial de Movimientos：** 实时搜索、按类型筛选、双击编辑与删除。
6. **Catálogos y Presupuesto：** 本地管理分类、支付方式和每月期初余额。

## 环境要求与安装

1. **Python 3.10+**（包含标准库 `sqlite3` 与 `tkinter`）。
2. 系统已安装 **FFmpeg**（用于转换 `.ogg`、`.opus`、`.mp3` 或 `.m4a` 等压缩语音文件）。
3. **可选 AI 后端：** OpenCode CLI 或运行在 `http://localhost:11434` 的本地 Ollama（若均不可用，将自动使用本地规则解析）。
4. 在项目目录下安装 Python 依赖：

```powershell
pip install -r requirements.txt
```

`requirements.txt` 包含的依赖包：

* `matplotlib>=3.8.0`
* `numpy>=1.26.0`
* `openai-whisper>=20231117`
* `openpyxl>=3.1.2`
* `pandas>=2.2.0`
* `scipy>=1.12.0`
* `sounddevice>=0.4.6`
* `tkcalendar>=1.6.1`

## 使用方法

### 启动图形界面（主控菜单）

```powershell
python app.py
```

### 编程调用示例

#### 记账与查询现金流（`datos.py` 与 `motor.py`）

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
    descripcion="城市交通",
)

print(motor.responder_consulta(anio=2026, mes="DICIEMBRE"))
```

#### 自然语言解析（`agente.py`）

```python
from datos import RepositorioFinanciero
from motor import MotorFinanciero
from agente import AgenteFinancieroIA

repo = RepositorioFinanciero()
motor = MotorFinanciero(repo)
agente = AgenteFinancieroIA()

result, warning = agente.interpretar_mensaje(
    "昨天用 Daviplata 支付了 42,000 COP 的晚餐外卖",
    cats_db=repo.obtener_categorias(),
    mps_db=repo.obtener_medios_pago(),
)

for mv in result["movimientos"]:
    motor.registrar_operacion(**mv)
```
