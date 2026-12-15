# Financial GPS with AI

[English](README.md) | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

Sistema modular de gestão e controle de finanças pessoais em Python, impulsionado por um **agente de inteligência artificial multimodal** capaz de operar por **notas de voz** e **entrada por teclado**.

## Propósito do projeto

**Financial GPS with AI** combina a estrutura contábil do controle de fluxo de caixa (classificação de lançamentos, rastreabilidade por meios de pagamento, controle orçamentário e métricas de saúde financeira) com uma interface gráfica em Tkinter e um agente conversacional para registrar operações e consultar análises diárias sem atrito.

## Capacidades principais

* **Controle de fluxo de caixa e orçamento:** Classifica movimentações em cinco módulos (`INGRESOS`, `COSTO DE VIDA`, `COSTOS NO ESENCIALES`, `AHORRO`, `DEUDA`), encadeia saldos iniciais mensais (`AUTO` / `MANUAL`), acompanha a regra orçamentária sugerida (`50/30/5/15`) e alerta desvios.
* **Rastreabilidade por meios de pagamento:** Controla entradas, saídas e fluxo líquido por conta ou meio de pagamento (`Nequi`, `Bancolombia`, `Daviplata`, `Mercado pago`, `Paypal`, `Binance`, `Efectivo`, `BBVA`, `Rappi Pay`, `AV. VILLAS` e métodos personalizados).
* **Agente de IA multimodal (voz e teclado):** Grava áudio do microfone ou importa arquivos de áudio (`.ogg`, `.opus`, `.mp3`, `.wav`, `.m4a`, `.flac`, `.webm`, `.aac`, `.wma`), transcreve fala em vários idiomas com Whisper e extrai valores, datas, categorias e meios de pagamento detectando ambiguidades antes de salvar.
* **Interface desktop multilíngue (8 idiomas):** Seletor de idioma ao vivo na barra lateral (`Español`, `English`, `Português`, `Français`, `Deutsch`, `Italiano`, `日本語`, `简体中文`) salvo localmente em `.ui_prefs.json`, com suporte de fontes CJK nos gráficos do Matplotlib.
* **Consultas e relatórios sob demanda:** Resumos por período, painel anualizado, 10 visões interativas no Matplotlib, tabelas sincronizadas, DataFrames em Pandas e exportação para Excel (`.xlsx`).

## Estrutura do projeto

```text
GITHUB/
├── app.py             # Interface Tkinter (Menu Mestre com 6 módulos)
├── agente.py          # Captura de voz, transcrição Whisper, roteamento LLM e NLU financeiro
├── motor.py           # Regras de negócio, validação, indicadores financeiros e consultas
├── datos.py           # Persistência SQLite (financial_gps.db), catálogos e exportação Excel
├── requirements.txt   # Dependências Python
├── README.md          # Documentação (English)
├── README.es.md       # Documentação (Español)
├── README.pt.md       # Documentação (Português)
├── README.fr.md       # Documentação (Français)
├── README.de.md       # Documentação (Deutsch)
├── README.it.md       # Documentação (Italiano)
├── README.ja.md       # Documentação (日本語)
└── README.zh.md       # Documentação (简体中文)
```

> Na primeira execução, `datos.py` inicializa automaticamente o banco SQLite local `financial_gps.db` dentro da pasta do projeto.

## Arquitetura do sistema

O código separa interface gráfica, lógica financeira, persistência de dados e processamento de IA/voz em camadas desacopladas:

```mermaid
flowchart LR
    U["Usuário (Voz / Teclado)"] --> APP["app.py - MenuMaestroGPSApp"]
    APP --> AG["agente.py - AgenteFinancieroIA"]
    APP --> MO["motor.py - MotorFinanciero"]
    APP --> DA["datos.py - RepositorioFinanciero"]
    AG -->|"Voz -> Texto"| WH["Whisper + FFmpeg"]
    AG -->|"NLU JSON"| LLM["ClienteIA (OpenCode / Ollama / Fallback local)"]
    AG -->|"parsear_importe()"| MO
    MO -->|"Consultas e registros"| DA
    DA --> DB[("financial_gps.db (SQLite)")]
    DA --> EX["Pandas DataFrame / Excel (.xlsx)"]
```

### 1. `datos.py` — Persistência, Catálogos e Exportação

Camada de persistência independente, sem dependências de Tkinter ou de módulos de IA.

* **Tabelas SQLite gerenciadas por `RepositorioFinanciero`:**
  * `movimientos`: `id`, `anio`, `mes`, `fecha`, `tipo`, `concepto`, `descripcion`, `importe`, `medio_pago`, `created_at`.
  * `categorias`: catálogo editável de categorias por tipo de movimento.
  * `medios_pago`: catálogo editável de contas e meios de pagamento.
  * `config_saldos`: saldo inicial por `(anio, mes)` nos modos `AUTO` ou `MANUAL`.
  * `presupuestos`: pesos orçamentários sugeridos por tipo (`PORC_SUGERIDO_DEFAULT`).
* **Consultas e exportação:** CRUD completo de lançamentos e catálogos, `movimientos_dataframe()` (Pandas) e `exportar_excel()` (OpenPyXL gerando as abas `ANUALIZADO` e `MOVIMIENTOS`).

### 2. `motor.py` — Lógica Financeira, Validação e Indicadores

Consome `RepositorioFinanciero` via injeção de dependência, sem SQL direto nem Tkinter.

* **Validação e formatação:** `validar_movimiento()`, `parsear_importe()` (suporta abreviações como `"45k"`, `"45 mil"` ou `"1.5 millones"`), `fmt_moneda()` e `fmt_pct()`.
* **Motor financeiro (`MotorFinanciero`):**
  * `registrar_operacion()`: valida regras de negócio antes da persistência.
  * `calcular_mes()`: calcula saldo inicial, entradas, saídas, fluxo líquido, saldo final, resumo e participação % por meio de pagamento, fluxo real vs. sugerido, alertas de orçamento e detalhamento por categoria.
  * `calcular_anio_completo()`: encadeia os 12 meses (`ENERO`–`DICIEMBRE`) e gera o consolidado `ANUALIZADO`.
  * `responder_consulta()`: gera resumos textuais e alertas orçamentários para consultas sob demanda.

### 3. `agente.py` — Voz, Transcrição e Agente de IA

Processa entradas multimodais sem acoplamento direto com Tkinter ou SQLite.

* **Áudio e reconhecimento de fala:** `GrabadorVoz` (captura mono `16000 Hz` via `sounddevice`, `numpy` e `scipy`), normalização via `buscar_ffmpeg()`, `convertir_a_wav()` e `consolidar_audios()`, e transcrição Whisper via `transcribir_audio_con_idioma()` (`--output_format json`) em 9 modos de idioma (`Automático`, `Español`, `Inglés`, `Portugués`, `Francés`, `Alemán`, `Italiano`, `Japonés`, `Chino simplificado`).
* **Roteamento LLM (`ClienteIA`):** Prioriza OpenCode CLI (`opencode/deepseek-v4.1-flash-free`) com detecção de limite de cota e fallback automático para Ollama local (`http://localhost:11434`, `ollama/qwen2.5:3b`).
* **NLU financeiro (`AgenteFinancieroIA`):** `interpretar_mensaje()` e `procesar_audio()` classificam intenção (`registro`, `consulta` ou `aclaracion`), extraem múltiplas operações por frase, sinalizam ambiguidades, refinam categorias pelo contexto e incluem fallback determinístico local (`_fallback_local`).

### 4. `app.py` — Interface Menu Mestre em Tkinter

Interface desktop (`MenuMaestroGPSApp`) com barra lateral de navegação, seletor global de ano/mês e idioma ao vivo (`UI_LANGUAGES`: 8 idiomas com suporte de fontes CJK no Matplotlib) e barra fixa de KPIs (`SALDO INICIAL`, `ENTRADAS`, `SALIDAS`, `FLUJO NETO`, `SALDO FINAL`).

1. **Inicio · Menú Maestro:** cartões de acesso rápido e alertas ativos de desvio orçamentário.
2. **Análisis y Gráficos:** 10 gráficos Matplotlib em tema escuro sincronizados com tabelas (`Saldos y Movimientos`, `Flujo de Caja Resumido`, `Distribución %`, `Resumen por Medios de Pago`, 5 detalhamentos por tipo e `Anualizado`).
3. **Agente IA (Voz y Chat):** gravação por microfone, envio de arquivos de áudio, chat em linguagem natural para lançamentos ou consultas e pré-visualização editável (com salvamento automático opcional).
4. **Registrar / Editar:** formulário manual com seletor de calendário e diagnóstico de saúde orçamentária.
5. **Historial de Movimientos:** busca em tempo real, filtro por tipo, edição com duplo clique e exclusão.
6. **Catálogos y Presupuesto:** gestão local de categorias, meios de pagamento e saldos iniciais mensais.

## Requisitos e instalação

1. **Python 3.10+** (`sqlite3` e `tkinter` da biblioteca padrão).
2. **FFmpeg** instalado no sistema (necessário para converter notas de voz comprimidas em `.ogg`, `.opus`, `.mp3` ou `.m4a`).
3. **Backend de IA opcional:** OpenCode CLI ou Ollama ativo em `http://localhost:11434` (opera com parser local baseado em regras se indisponível).
4. Instale as dependências Python na pasta do projeto:

```powershell
pip install -r requirements.txt
```

Pacotes em `requirements.txt`:

* `matplotlib>=3.8.0`
* `numpy>=1.26.0`
* `openai-whisper>=20231117`
* `openpyxl>=3.1.2`
* `pandas>=2.2.0`
* `scipy>=1.12.0`
* `sounddevice>=0.4.6`
* `tkcalendar>=1.6.1`

## Uso

### Executar a interface gráfica (Menu Mestre)

```powershell
python app.py
```

### Uso programático

#### Registrar operações e consultar fluxo de caixa (`datos.py` e `motor.py`)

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

#### Interpretar linguagem natural (`agente.py`)

```python
from datos import RepositorioFinanciero
from motor import MotorFinanciero
from agente import AgenteFinancieroIA

repo = RepositorioFinanciero()
motor = MotorFinanciero(repo)
agente = AgenteFinancieroIA()

result, warning = agente.interpretar_mensaje(
    "Ontem paguei 42.000 COP de delivery pelo Daviplata",
    cats_db=repo.obtener_categorias(),
    mps_db=repo.obtener_medios_pago(),
)

for mv in result["movimientos"]:
    motor.registrar_operacion(**mv)
```
