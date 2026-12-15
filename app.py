# -*- coding: utf-8 -*-
"""Menú Maestro de GPS Financiero con IA Multimodal (`app.py`).

Interfaz gráfica Tkinter multilingüe (8 idiomas, igual que GWA) que unifica:
- `datos.py`  -> Persistencia SQLite, catálogos, presupuestos y exportación Excel.
- `motor.py`  -> Cálculos de flujo de caja, indicadores, alertas y consultas.
- `agente.py` -> Grabación de voz, transcripción Whisper y agente NLU multilingüe.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import queue
import re
import tempfile
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("TkAgg")
matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Yu Gothic", "Segoe UI", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.ticker as mticker

try:
    from tkcalendar import DateEntry
except ImportError:
    DateEntry = None

from agente import (
    AgenteFinancieroIA,
    ClienteIA,
    FORMATOS_AUDIO,
    GrabadorVoz,
    IDIOMAS_AUDIO,
    IDIOMAS_RESPUESTA,
    MODELOS_WHISPER,
    OLLAMA_DEFAULT,
    OPENCODE_DEFAULT,
)
from datos import MESES, TIPOS_MOVIMIENTO, RepositorioFinanciero
from motor import MotorFinanciero, fmt_moneda, fmt_pct, parsear_importe


PREFS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".ui_prefs.json")

# Paleta oscura corporativa
BG = "#0F172A"
PANEL = "#111827"
CARD = "#1F2937"
CARD_HI = "#273449"
INPUT_BG = "#0B1220"
ACCENT = "#2563EB"
ACCENT_HI = "#1D4ED8"
OK = "#10B981"
WARN = "#F59E0B"
DANGER = "#EF4444"
PURPLE = "#8B5CF6"
CYAN = "#06B6D4"
TEXT = "#E5E7EB"
MUTED = "#9CA3AF"
BORDER = "#334155"

COLOR_TIPO = {
    "INGRESOS": OK,
    "COSTO DE VIDA": "#3B82F6",
    "COSTOS NO ESENCIALES": WARN,
    "AHORRO": CYAN,
    "DEUDA": DANGER,
    "FLUJO NETO": PURPLE,
}

UI_LANGUAGES = {
    "Español": "es",
    "English": "en",
    "Português": "pt",
    "Français": "fr",
    "Deutsch": "de",
    "Italiano": "it",
    "日本語": "ja",
    "简体中文": "zh",
}

VISTAS_KEYS = [
    "Saldos y Movimientos",
    "Flujo de Caja Resumido",
    "Distribución de los Movimientos",
    "Resumen por Medios de Pago",
    "Ingresos",
    "Costo de Vida",
    "Costos No Esenciales",
    "Ahorro",
    "Deuda",
    "Anualizado",
]

VISTA_A_TIPO = {
    "Ingresos": "INGRESOS",
    "Costo de Vida": "COSTO DE VIDA",
    "Costos No Esenciales": "COSTOS NO ESENCIALES",
    "Ahorro": "AHORRO",
    "Deuda": "DEUDA",
}

MESES_I18N = {
    "es": ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE", "ANUALIZADO"],
    "en": ["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER", "ANNUALIZED"],
    "pt": ["JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL", "MAIO", "JUNHO", "JULHO", "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO", "ANUALIZADO"],
    "fr": ["JANVIER", "FÉVRIER", "MARS", "AVRIL", "MAI", "JUIN", "JUILLET", "AOÛT", "SEPTEMBRE", "OCTOBRE", "NOVEMBRE", "DÉCEMBRE", "ANNUALISÉ"],
    "de": ["JANUAR", "FEBRUAR", "MÄRZ", "APRIL", "MAI", "JUNI", "JULI", "AUGUST", "SEPTEMBER", "OKTOBER", "NOVEMBER", "DEZEMBER", "JAHRESÜBERSICHT"],
    "it": ["GENNAIO", "FEBBRAIO", "MARZO", "APRILE", "MAGGIO", "GIUGNO", "LUGLIO", "AGOSTO", "SETTEMBRE", "OTTOBRE", "NOVEMBRE", "DICEMBRE", "ANNUALIZZATO"],
    "ja": ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月", "年間合計"],
    "zh": ["一月", "二月", "三月", "四月", "五月", "六月", "七月", "八月", "九月", "十月", "十一月", "十二月", "年度汇总"],
}

TIPOS_I18N = {
    "es": {"INGRESOS": "INGRESOS", "COSTO DE VIDA": "COSTO DE VIDA", "COSTOS NO ESENCIALES": "COSTOS NO ESENCIALES", "AHORRO": "AHORRO", "DEUDA": "DEUDA", "FLUJO NETO": "FLUJO NETO"},
    "en": {"INGRESOS": "INCOME", "COSTO DE VIDA": "LIVING COST", "COSTOS NO ESENCIALES": "NON-ESSENTIAL", "AHORRO": "SAVINGS", "DEUDA": "DEBT", "FLUJO NETO": "NET FLOW"},
    "pt": {"INGRESOS": "RECEITAS", "COSTO DE VIDA": "CUSTO DE VIDA", "COSTOS NO ESENCIALES": "NÃO ESSENCIAIS", "AHORRO": "POUPANÇA", "DEUDA": "DÍVIDA", "FLUJO NETO": "FLUXO LÍQUIDO"},
    "fr": {"INGRESOS": "REVENUS", "COSTO DE VIDA": "COÛT DE LA VIE", "COSTOS NO ESENCIALES": "NON ESSENTIELS", "AHORRO": "ÉPARGNE", "DEUDA": "DETTE", "FLUJO NETO": "FLUX NET"},
    "de": {"INGRESOS": "EINKOMMEN", "COSTO DE VIDA": "LEBENSKOSTEN", "COSTOS NO ESENCIALES": "NICHT ESSENZIELL", "AHORRO": "ERSPARNISSE", "DEUDA": "SCHULDEN", "FLUJO NETO": "NETTOFLUSS"},
    "it": {"INGRESOS": "ENTRATE", "COSTO DE VIDA": "COSTO DELLA VITA", "COSTOS NO ESENCIALES": "NON ESSENZIALI", "AHORRO": "RISPARMIO", "DEUDA": "DEBITI", "FLUJO NETO": "FLUSSO NETTO"},
    "ja": {"INGRESOS": "収入", "COSTO DE VIDA": "生活費", "COSTOS NO ESENCIALES": "非必須支出", "AHORRO": "貯蓄", "DEUDA": "負債", "FLUJO NETO": "純キャッシュフロー"},
    "zh": {"INGRESOS": "收入", "COSTO DE VIDA": "生活成本", "COSTOS NO ESENCIALES": "非必要支出", "AHORRO": "储蓄", "DEUDA": "债务", "FLUJO NETO": "净现金流"},
}

STRINGS = {
    "es": {
        "app_title": "Financial GPS with AI · Menú Maestro",
        "brand_sub": "MENÚ MAESTRO CON IA",
        "period_active": "PERÍODO ACTIVO",
        "ui_lang": "IDIOMA INTERFAZ",
        "modules": "MÓDULOS",
        "nav_inicio": "🏠  Inicio · Menú Maestro",
        "nav_analisis": "📊  Análisis y Gráficos",
        "nav_agente": "🎙  Agente IA (Voz y Chat)",
        "nav_registro": "➕  Registrar / Editar",
        "nav_historial": "🧾  Historial de Movimientos",
        "nav_config": "⚙️  Catálogos y Presupuesto",
        "export_xlsx": "📥  Exportar Excel (.xlsx)",
        "kpi_ini": "SALDO INICIAL",
        "kpi_ent": "ENTRADAS",
        "kpi_sal": "SALIDAS",
        "kpi_fn": "FLUJO NETO",
        "kpi_fin": "SALDO FINAL",
        "year_full": "Año completo",
        "regs_in": "{n} registros en {m}",
        "pct_of_in": "{p:.1f}% de entradas",
        "margin": "Margen: {p:.1f}%",
        "close_of": "Cierre {m} {y}",
        "welcome_t": "Bienvenido al Menú Maestro de Financial GPS",
        "welcome_d": "Elige un módulo para registrar movimientos manualmente, dictar notas de voz a la IA, consultar análisis o ajustar presupuestos.",
        "cta_voice": "🎙 Hablar / Escribir al Agente IA ahora",
        "c_ag_t": "🎙 Agente IA (Voz y Chat)",
        "c_ag_d": "Dicta operaciones por micrófono, sube notas de voz o haz consultas en lenguaje natural.",
        "c_an_t": "📊 Análisis y Gráficos",
        "c_an_d": "10 vistas financieras: Saldos, Flujo 50/30/5/15, Medios de Pago, Categorías y Anualizado.",
        "c_re_t": "➕ Registrar Movimiento",
        "c_re_d": "Ingreso manual rápido de entradas, gastos, ahorros o pagos de deuda con validación.",
        "c_hi_t": "🧾 Historial Completo",
        "c_hi_d": "Filtra, busca, edita con doble clic o elimina registros guardados en SQLite.",
        "c_cf_t": "⚙️ Catálogos y Presupuestos",
        "c_cf_d": "Personaliza categorías, medios de pago, saldos iniciales y metas % por categoría.",
        "c_ex_t": "📥 Exportar Excel (.xlsx)",
        "c_ex_d": "Genera un libro Excel con hoja ANUALIZADO y detalle de todos los movimientos.",
        "open_mod": "Abrir módulo →",
        "export_go": "Exportar →",
        "alerts_warn": "Alertas de presupuesto ({m} {y}): ",
        "alerts_ok": "Salud financiera ({m} {y}): Sin alertas de desviación presupuestal.",
        "pills": ["Saldos", "Flujo Caja", "Distribución %", "Medios Pago", "Ingresos", "Costo Vida", "No Esenciales", "Ahorro", "Deuda", "Anualizado"],
        "views": ["Saldos y Movimientos", "Flujo de Caja Resumido", "Distribución de los Movimientos", "Resumen por Medios de Pago", "Ingresos", "Costo de Vida", "Costos No Esenciales", "Ahorro", "Deuda", "Anualizado"],
        "rec_voice": "🎙 Grabar Nota de Voz",
        "stop_voice": "⏹ Detener y Procesar",
        "up_audio": "📁 Subir Audio (.ogg/.mp3/.wav)",
        "lang": "Idioma:",
        "reply": "Responder:",
        "autosave": "Auto-guardar",
        "msg_lbl": "Mensaje / Consulta:",
        "send_agent": "Enviar al Agente",
        "pending_lbl": "Operaciones detectadas pendientes de consolidar:",
        "confirm_save": "Confirmar y Guardar",
        "remove_row": "Quitar fila",
        "chat_greeting": "Hola, soy tu Agente Financiero IA. Puedes grabarme notas de voz, subir audios o escribirme para registrar operaciones (ej: 'Hoy gasté 35 mil en comida con Nequi') o pedir resúmenes (ej: '¿Cómo van mis gastos en diciembre?').",
        "col_date": "Fecha",
        "col_month": "Mes",
        "col_type": "Tipo",
        "col_cat": "Categoría",
        "col_mp": "Medio Pago",
        "col_amt": "Importe",
        "col_desc": "Descripción",
        "form_new": "Registrar Nuevo Movimiento",
        "form_edit": "Editando Movimiento #{id}",
        "lbl_date": "Fecha (DD/MM/AAAA):",
        "lbl_type": "Tipo de Movimiento:",
        "lbl_cat": "Categoría / Concepto:",
        "lbl_mp": "Medio de Pago:",
        "lbl_amt": "Importe:",
        "lbl_desc": "Descripción:",
        "btn_save": "Guardar Movimiento",
        "btn_update": "Actualizar Movimiento",
        "btn_cancel": "Cancelar Edición",
        "health_tit": "Salud Financiera del Período (Control Presupuestal)",
        "meta_pct": "meta",
        "search": "Buscar:",
        "all": "TODOS",
        "edit_sel": "Editar Seleccionado",
        "delete": "Eliminar",
        "hist_sum": "{n} movimiento(s) · Suma filtrada: {s}",
        "cats_tit": "Categorías",
        "mps_tit": "Medios de Pago",
        "saldos_tit": "Saldos Iniciales (Doble clic)",
        "col_mode": "Modo",
        "col_ini": "Inicial",
        "col_fin": "Final",
        "total_yr": "TOTAL ANUAL",
        "gran_total": "GRAN TOTAL",
        "pct_real": "% REAL",
        "pct_sug": "% SUGERIDO",
        "concept": "Concepto",
        "chart_bal": "Balance · {m}",
        "chart_comp": "Composición de Salidas",
        "chart_fc": "Flujo de Caja Resumido (% Real vs Sugerido)",
        "chart_dist": "Distribución % por Medio de Pago",
        "chart_mp": "Resumen por Medios de Pago",
        "chart_cat": "{t} por Categoría",
        "chart_cat_mp": "{t} por Medio de Pago",
        "chart_yr_bars": "Entradas vs Salidas Mensuales",
        "chart_yr_line": "Evolución del Saldo Final",
        "no_data": "Sin datos",
        "no_outflows": "Sin salidas registradas",
    },
    "en": {
        "app_title": "Financial GPS with AI · Master Menu",
        "brand_sub": "AI MASTER MENU",
        "period_active": "ACTIVE PERIOD",
        "ui_lang": "INTERFACE LANGUAGE",
        "modules": "MODULES",
        "nav_inicio": "🏠  Home · Master Menu",
        "nav_analisis": "📊  Analytics & Charts",
        "nav_agente": "🎙  AI Agent (Voice & Chat)",
        "nav_registro": "➕  Add / Edit Transaction",
        "nav_historial": "🧾  Transaction History",
        "nav_config": "⚙️  Catalogs & Budgets",
        "export_xlsx": "📥  Export Excel (.xlsx)",
        "kpi_ini": "OPENING BALANCE",
        "kpi_ent": "INFLOWS",
        "kpi_sal": "OUTFLOWS",
        "kpi_fn": "NET CASH FLOW",
        "kpi_fin": "ENDING BALANCE",
        "year_full": "Full Year",
        "regs_in": "{n} records in {m}",
        "pct_of_in": "{p:.1f}% of inflows",
        "margin": "Margin: {p:.1f}%",
        "close_of": "Closing {m} {y}",
        "welcome_t": "Welcome to the Financial GPS Master Menu",
        "welcome_d": "Pick a module to log transactions manually, dictate voice notes to the AI, explore charts, or manage budgets.",
        "cta_voice": "🎙 Talk / Write to the AI Agent now",
        "c_ag_t": "🎙 AI Agent (Voice & Chat)",
        "c_ag_d": "Dictate operations via mic, upload voice notes, or ask financial questions in natural language.",
        "c_an_t": "📊 Analytics & Charts",
        "c_an_d": "10 financial views: Balances, 50/30/5/15 Cash Flow, Payment Methods, Categories, and Annualized.",
        "c_re_t": "➕ Add Transaction",
        "c_re_d": "Fast manual entry for income, expenses, savings, or debt payments with validation.",
        "c_hi_t": "🧾 Full History",
        "c_hi_d": "Search, filter, double-click to edit, or delete transactions stored in SQLite.",
        "c_cf_t": "⚙️ Catalogs & Budgets",
        "c_cf_d": "Customize categories, payment methods, monthly opening balances, and budget targets.",
        "c_ex_t": "📥 Export Excel (.xlsx)",
        "c_ex_d": "Generate an Excel workbook with an ANNUALIZED summary and full transaction log.",
        "open_mod": "Open module →",
        "export_go": "Export →",
        "alerts_warn": "Budget alerts ({m} {y}): ",
        "alerts_ok": "Financial health ({m} {y}): No budget deviation alerts.",
        "pills": ["Balances", "Cash Flow", "Share %", "Pay Methods", "Income", "Living Cost", "Non-Essential", "Savings", "Debt", "Annualized"],
        "views": ["Balances & Movements", "Cash Flow Summary", "Movements Distribution", "Summary by Payment Method", "Income", "Living Cost", "Non-Essential Costs", "Savings", "Debt", "Annualized"],
        "rec_voice": "🎙 Record Voice Note",
        "stop_voice": "⏹ Stop & Process",
        "up_audio": "📁 Upload Audio (.ogg/.mp3/.wav)",
        "lang": "Language:",
        "reply": "Reply in:",
        "autosave": "Auto-save",
        "msg_lbl": "Message / Query:",
        "send_agent": "Send to Agent",
        "pending_lbl": "Detected operations pending confirmation:",
        "confirm_save": "Confirm & Save",
        "remove_row": "Remove row",
        "chat_greeting": "Hi! I'm your AI Financial Agent. Record voice notes, upload audio files, or type to log transactions (e.g. 'Spent 35k on lunch via Nequi') or ask summaries (e.g. 'How are my December expenses?').",
        "col_date": "Date",
        "col_month": "Month",
        "col_type": "Type",
        "col_cat": "Category",
        "col_mp": "Pay Method",
        "col_amt": "Amount",
        "col_desc": "Description",
        "form_new": "Register New Transaction",
        "form_edit": "Editing Transaction #{id}",
        "lbl_date": "Date (DD/MM/YYYY):",
        "lbl_type": "Transaction Type:",
        "lbl_cat": "Category / Concept:",
        "lbl_mp": "Payment Method:",
        "lbl_amt": "Amount:",
        "lbl_desc": "Description:",
        "btn_save": "Save Transaction",
        "btn_update": "Update Transaction",
        "btn_cancel": "Cancel Edit",
        "health_tit": "Period Financial Health (Budget Control)",
        "meta_pct": "target",
        "search": "Search:",
        "all": "ALL",
        "edit_sel": "Edit Selected",
        "delete": "Delete",
        "hist_sum": "{n} transaction(s) · Filtered sum: {s}",
        "cats_tit": "Categories",
        "mps_tit": "Payment Methods",
        "saldos_tit": "Opening Balances (Double click)",
        "col_mode": "Mode",
        "col_ini": "Opening",
        "col_fin": "Ending",
        "total_yr": "ANNUAL TOTAL",
        "gran_total": "GRAND TOTAL",
        "pct_real": "% ACTUAL",
        "pct_sug": "% TARGET",
        "concept": "Concept",
        "chart_bal": "Balance · {m}",
        "chart_comp": "Outflows Breakdown",
        "chart_fc": "Cash Flow Summary (% Actual vs Target)",
        "chart_dist": "Distribution % by Payment Method",
        "chart_mp": "Summary by Payment Method",
        "chart_cat": "{t} by Category",
        "chart_cat_mp": "{t} by Payment Method",
        "chart_yr_bars": "Monthly Inflows vs Outflows",
        "chart_yr_line": "Ending Balance Trend",
        "no_data": "No data",
        "no_outflows": "No outflows recorded",
    },
    "pt": {
        "app_title": "Financial GPS with AI · Menu Mestre",
        "brand_sub": "MENU MESTRE COM IA",
        "period_active": "PERÍODO ATIVO",
        "ui_lang": "IDIOMA DA INTERFACE",
        "modules": "MÓDULOS",
        "nav_inicio": "🏠  Início · Menu Mestre",
        "nav_analisis": "📊  Análises e Gráficos",
        "nav_agente": "🎙  Agente IA (Voz e Chat)",
        "nav_registro": "➕  Registrar / Editar",
        "nav_historial": "🧾  Histórico",
        "nav_config": "⚙️  Catálogos e Orçamento",
        "export_xlsx": "📥  Exportar Excel (.xlsx)",
        "kpi_ini": "SALDO INICIAL",
        "kpi_ent": "ENTRADAS",
        "kpi_sal": "SAÍDAS",
        "kpi_fn": "FLUXO LÍQUIDO",
        "kpi_fin": "SALDO FINAL",
        "year_full": "Ano inteiro",
        "regs_in": "{n} registros em {m}",
        "pct_of_in": "{p:.1f}% das entradas",
        "margin": "Margem: {p:.1f}%",
        "close_of": "Fechamento {m} {y}",
        "welcome_t": "Bem-vindo ao Menu Mestre do Financial GPS",
        "welcome_d": "Escolha um módulo para lançar operações manualmente, ditar notas de voz à IA, ver gráficos ou ajustar orçamentos.",
        "cta_voice": "🎙 Falar / Escrever para o Agente IA",
        "c_ag_t": "🎙 Agente IA (Voz e Chat)",
        "c_ag_d": "Dite operações pelo microfone, envie áudios ou consulte em linguagem natural.",
        "c_an_t": "📊 Análises e Gráficos",
        "c_an_d": "10 visões financeiras: Saldos, Fluxo 50/30/5/15, Meios de Pagamento, Categorias e Anualizado.",
        "c_re_t": "➕ Novo Lançamento",
        "c_re_d": "Registro manual rápido de receitas, despesas, poupança ou dívidas com validação.",
        "c_hi_t": "🧾 Histórico Completo",
        "c_hi_d": "Pesquise, filtre, edite com duplo clique ou exclua registros no SQLite.",
        "c_cf_t": "⚙️ Catálogos e Orçamentos",
        "c_cf_d": "Personalize categorias, meios de pagamento, saldos iniciais e metas %.",
        "c_ex_t": "📥 Exportar Excel (.xlsx)",
        "c_ex_d": "Gere uma planilha Excel com aba ANUALIZADO e detalhes dos movimentos.",
        "open_mod": "Abrir módulo →",
        "export_go": "Exportar →",
        "alerts_warn": "Alertas de orçamento ({m} {y}): ",
        "alerts_ok": "Saúde financeira ({m} {y}): Sem alertas de desvio.",
        "pills": ["Saldos", "Fluxo Caixa", "Distribuição %", "Pagamentos", "Receitas", "Custo Vida", "Não Essenc.", "Poupança", "Dívida", "Anualizado"],
        "views": ["Saldos e Movimentos", "Fluxo de Caixa Resumido", "Distribuição %", "Resumo por Meio de Pagamento", "Receitas", "Custo de Vida", "Custos Não Essenciais", "Poupança", "Dívida", "Anualizado"],
        "rec_voice": "🎙 Gravar Nota de Voz",
        "stop_voice": "⏹ Parar e Processar",
        "up_audio": "📁 Enviar Áudio (.ogg/.mp3/.wav)",
        "lang": "Idioma:",
        "reply": "Responder:",
        "autosave": "Salvar auto",
        "msg_lbl": "Mensagem / Consulta:",
        "send_agent": "Enviar ao Agente",
        "pending_lbl": "Operações detectadas aguardando confirmação:",
        "confirm_save": "Confirmar e Salvar",
        "remove_row": "Remover linha",
        "chat_greeting": "Olá! Sou seu Agente Financeiro IA. Envie áudio ou digite para registrar lançamentos ou consultar seus resumos financeiros.",
        "col_date": "Data", "col_month": "Mês", "col_type": "Tipo", "col_cat": "Categoria", "col_mp": "Meio Pag.", "col_amt": "Valor", "col_desc": "Descrição",
        "form_new": "Registrar Novo Movimento", "form_edit": "Editando Movimento #{id}",
        "lbl_date": "Data (DD/MM/AAAA):", "lbl_type": "Tipo:", "lbl_cat": "Categoria:", "lbl_mp": "Meio de Pagamento:", "lbl_amt": "Valor:", "lbl_desc": "Descrição:",
        "btn_save": "Salvar Movimento", "btn_update": "Atualizar Movimento", "btn_cancel": "Cancelar",
        "health_tit": "Saúde Financeira do Período", "meta_pct": "meta",
        "search": "Buscar:", "all": "TODOS", "edit_sel": "Editar", "delete": "Excluir",
        "hist_sum": "{n} lançamento(s) · Soma: {s}",
        "cats_tit": "Categorias", "mps_tit": "Meios de Pagamento", "saldos_tit": "Saldos Iniciais (Duplo clique)",
        "col_mode": "Modo", "col_ini": "Inicial", "col_fin": "Final", "total_yr": "TOTAL ANUAL", "gran_total": "TOTAL GERAL",
        "pct_real": "% REAL", "pct_sug": "% META", "concept": "Conceito",
        "chart_bal": "Saldo · {m}", "chart_comp": "Composição das Saídas", "chart_fc": "Fluxo de Caixa (% Real vs Meta)",
        "chart_dist": "Distribuição % por Meio de Pagamento", "chart_mp": "Resumo por Meio de Pagamento",
        "chart_cat": "{t} por Categoria", "chart_cat_mp": "{t} por Meio de Pagamento",
        "chart_yr_bars": "Entradas vs Saídas Mensais", "chart_yr_line": "Evolução do Saldo Final",
        "no_data": "Sem dados", "no_outflows": "Sem saídas registradas",
    },
    "fr": {
        "app_title": "Financial GPS with AI · Menu Principal",
        "brand_sub": "MENU PRINCIPAL IA",
        "period_active": "PÉRIODE ACTIVE",
        "ui_lang": "LANGUE INTERFACE",
        "modules": "MODULES",
        "nav_inicio": "🏠  Accueil · Menu Principal",
        "nav_analisis": "📊  Analyses et Graphiques",
        "nav_agente": "🎙  Agent IA (Voix et Chat)",
        "nav_registro": "➕  Ajouter / Modifier",
        "nav_historial": "🧾  Historique",
        "nav_config": "⚙️  Catalogues et Budgets",
        "export_xlsx": "📥  Exporter Excel (.xlsx)",
        "kpi_ini": "SOLDE INITIAL", "kpi_ent": "ENTRÉES", "kpi_sal": "SORTIES", "kpi_fn": "FLUX NET", "kpi_fin": "SOLDE FINAL",
        "year_full": "Année complète", "regs_in": "{n} opérations en {m}", "pct_of_in": "{p:.1f}% des entrées", "margin": "Marge : {p:.1f}%", "close_of": "Clôture {m} {y}",
        "welcome_t": "Bienvenue dans Financial GPS", "welcome_d": "Choisissez un module pour saisir manuellement, dicter à l'IA, consulter les graphiques ou gérer vos budgets.",
        "cta_voice": "🎙 Parler / Écrire à l'Agent IA",
        "c_ag_t": "🎙 Agent IA (Voix et Chat)", "c_ag_d": "Dictez par micro, importez des audios ou posez vos questions en langage naturel.",
        "c_an_t": "📊 Analyses et Graphiques", "c_an_d": "10 vues : Soldes, Flux 50/30/5/15, Moyens de paiement, Catégories et Annualisé.",
        "c_re_t": "➕ Ajouter une Opération", "c_re_d": "Saisie manuelle rapide des revenus, dépenses, épargne ou dettes.",
        "c_hi_t": "🧾 Historique Complet", "c_hi_d": "Recherchez, filtrez, modifiez ou supprimez vos opérations SQLite.",
        "c_cf_t": "⚙️ Catalogues et Budgets", "c_cf_d": "Personnalisez catégories, moyens de paiement et soldes d'ouverture.",
        "c_ex_t": "📥 Exporter Excel (.xlsx)", "c_ex_d": "Générez un classeur Excel annualisé avec le détail complet.",
        "open_mod": "Ouvrir →", "export_go": "Exporter →",
        "alerts_warn": "Alertes budget ({m} {y}) : ", "alerts_ok": "Santé financière ({m} {y}) : Aucun dépassement.",
        "pills": ["Soldes", "Flux", "Part %", "Paiements", "Revenus", "Vie", "Non Essent.", "Épargne", "Dette", "Annualisé"],
        "views": ["Soldes et Mouvements", "Flux de Trésorerie", "Répartition %", "Résumé par Paiement", "Revenus", "Coût de la Vie", "Non Essentiels", "Épargne", "Dette", "Annualisé"],
        "rec_voice": "🎙 Enregistrer Voix", "stop_voice": "⏹ Arrêter et Traiter", "up_audio": "📁 Importer Audio",
        "lang": "Langue :", "reply": "Réponse :", "autosave": "Auto-enreg.", "msg_lbl": "Message / Requête :", "send_agent": "Envoyer",
        "pending_lbl": "Opérations détectées à confirmer :", "confirm_save": "Confirmer et Enregistrer", "remove_row": "Supprimer ligne",
        "chat_greeting": "Bonjour ! Je suis votre Agent Financier IA. Parlez ou écrivez pour enregistrer des opérations ou demander un bilan.",
        "col_date": "Date", "col_month": "Mois", "col_type": "Type", "col_cat": "Catégorie", "col_mp": "Paiement", "col_amt": "Montant", "col_desc": "Description",
        "form_new": "Nouvelle Opération", "form_edit": "Modification #{id}",
        "lbl_date": "Date (JJ/MM/AAAA) :", "lbl_type": "Type :", "lbl_cat": "Catégorie :", "lbl_mp": "Moyen de paiement :", "lbl_amt": "Montant :", "lbl_desc": "Description :",
        "btn_save": "Enregistrer", "btn_update": "Mettre à jour", "btn_cancel": "Annuler",
        "health_tit": "Santé Financière de la Période", "meta_pct": "cible",
        "search": "Rechercher :", "all": "TOUS", "edit_sel": "Modifier", "delete": "Supprimer",
        "hist_sum": "{n} opération(s) · Total : {s}",
        "cats_tit": "Catégories", "mps_tit": "Moyens de Paiement", "saldos_tit": "Soldes Initiaux (Double clic)",
        "col_mode": "Mode", "col_ini": "Initial", "col_fin": "Final", "total_yr": "TOTAL ANNUEL", "gran_total": "TOTAL GÉNÉRAL",
        "pct_real": "% RÉEL", "pct_sug": "% CIBLE", "concept": "Concept",
        "chart_bal": "Solde · {m}", "chart_comp": "Répartition des Sorties", "chart_fc": "Flux (% Réel vs Cible)",
        "chart_dist": "Part % par Moyen de Paiement", "chart_mp": "Résumé par Moyen de Paiement",
        "chart_cat": "{t} par Catégorie", "chart_cat_mp": "{t} par Moyen de Paiement",
        "chart_yr_bars": "Entrées vs Sorties Mensuelles", "chart_yr_line": "Évolution du Solde Final",
        "no_data": "Aucune donnée", "no_outflows": "Aucune sortie enregistrée",
    },
    "de": {
        "app_title": "Financial GPS with AI · Hauptmenü",
        "brand_sub": "KI-HAUPTMENÜ",
        "period_active": "AKTIVER ZEITRAUM",
        "ui_lang": "SPRACHE",
        "modules": "MODULE",
        "nav_inicio": "🏠  Start · Hauptmenü",
        "nav_analisis": "📊  Analysen & Diagramme",
        "nav_agente": "🎙  KI-Agent (Sprache & Chat)",
        "nav_registro": "➕  Erfassen / Bearbeiten",
        "nav_historial": "🧾  Verlauf",
        "nav_config": "⚙️  Kataloge & Budgets",
        "export_xlsx": "📥  Excel Export (.xlsx)",
        "kpi_ini": "ANFANGSSALDO", "kpi_ent": "EINNAHMEN", "kpi_sal": "AUSGABEN", "kpi_fn": "NETTOFLUSS", "kpi_fin": "ENDSALDO",
        "year_full": "Gesamtjahr", "regs_in": "{n} Buchungen in {m}", "pct_of_in": "{p:.1f}% der Einnahmen", "margin": "Marge: {p:.1f}%", "close_of": "Abschluss {m} {y}",
        "welcome_t": "Willkommen im Financial GPS Hauptmenü", "welcome_d": "Wählen Sie ein Modul für manuelle Buchungen, Sprachnotizen an die KI, Analysen oder Budgets.",
        "cta_voice": "🎙 Mit dem KI-Agenten sprechen / schreiben",
        "c_ag_t": "🎙 KI-Agent (Sprache & Chat)", "c_ag_d": "Per Mikrofon diktieren, Audios hochladen oder Fragen in natürlicher Sprache stellen.",
        "c_an_t": "📊 Analysen & Diagramme", "c_an_d": "10 Ansichten: Salden, 50/30/5/15-Cashflow, Zahlungsmittel, Kategorien & Jahresbericht.",
        "c_re_t": "➕ Buchung Erfassen", "c_re_d": "Schnelle manuelle Eingabe von Einnahmen, Ausgaben, Ersparnissen oder Schulden.",
        "c_hi_t": "🧾 Buchungsverlauf", "c_hi_d": "Suchen, filtern, per Doppelklick bearbeiten oder löschen.",
        "c_cf_t": "⚙️ Kataloge & Budgets", "c_cf_d": "Kategorien, Zahlungsmittel und monatliche Anfangssalden verwalten.",
        "c_ex_t": "📥 Excel Export (.xlsx)", "c_ex_d": "Excel-Arbeitsmappe mit Jahresübersicht und allen Buchungen erstellen.",
        "open_mod": "Öffnen →", "export_go": "Export →",
        "alerts_warn": "Budgetwarnungen ({m} {y}): ", "alerts_ok": "Finanzstatus ({m} {y}): Keine Budgetabweichungen.",
        "pills": ["Salden", "Cashflow", "Anteil %", "Zahlung", "Einkommen", "Leben", "Sonstiges", "Sparen", "Schulden", "Jahr"],
        "views": ["Salden & Bewegungen", "Cashflow-Übersicht", "Verteilung %", "Nach Zahlungsmittel", "Einkommen", "Lebenskosten", "Nicht Essenziell", "Ersparnisse", "Schulden", "Jahresübersicht"],
        "rec_voice": "🎙 Sprachnotiz aufnehmen", "stop_voice": "⏹ Stopp & Verarbeiten", "up_audio": "📁 Audio hochladen",
        "lang": "Sprache:", "reply": "Antwort:", "autosave": "Auto-Speichern", "msg_lbl": "Nachricht / Anfrage:", "send_agent": "Senden",
        "pending_lbl": "Erkannte Buchungen zur Bestätigung:", "confirm_save": "Bestätigen & Speichern", "remove_row": "Zeile entfernen",
        "chat_greeting": "Hallo! Ich bin Ihr KI-Finanzagent. Sprechen oder schreiben Sie mir für Buchungen oder Auswertungen.",
        "col_date": "Datum", "col_month": "Monat", "col_type": "Typ", "col_cat": "Kategorie", "col_mp": "Zahlung", "col_amt": "Betrag", "col_desc": "Beschreibung",
        "form_new": "Neue Buchung erfassen", "form_edit": "Buchung #{id} bearbeiten",
        "lbl_date": "Datum (TT/MM/JJJJ):", "lbl_type": "Typ:", "lbl_cat": "Kategorie:", "lbl_mp": "Zahlungsmittel:", "lbl_amt": "Betrag:", "lbl_desc": "Beschreibung:",
        "btn_save": "Speichern", "btn_update": "Aktualisieren", "btn_cancel": "Abbrechen",
        "health_tit": "Finanzgesundheit des Zeitraums", "meta_pct": "Ziel",
        "search": "Suche:", "all": "ALLE", "edit_sel": "Bearbeiten", "delete": "Löschen",
        "hist_sum": "{n} Buchung(en) · Summe: {s}",
        "cats_tit": "Kategorien", "mps_tit": "Zahlungsmittel", "saldos_tit": "Anfangssalden (Doppelklick)",
        "col_mode": "Modus", "col_ini": "Anfang", "col_fin": "Ende", "total_yr": "JAHRESSUMME", "gran_total": "GESAMT",
        "pct_real": "% IST", "pct_sug": "% ZIEL", "concept": "Konzept",
        "chart_bal": "Saldo · {m}", "chart_comp": "Ausgabenstruktur", "chart_fc": "Cashflow (% Ist vs Ziel)",
        "chart_dist": "Anteil % nach Zahlungsmittel", "chart_mp": "Übersicht nach Zahlungsmittel",
        "chart_cat": "{t} nach Kategorie", "chart_cat_mp": "{t} nach Zahlungsmittel",
        "chart_yr_bars": "Monatliche Einnahmen vs Ausgaben", "chart_yr_line": "Endsaldo-Verlauf",
        "no_data": "Keine Daten", "no_outflows": "Keine Ausgaben",
    },
    "it": {
        "app_title": "Financial GPS with AI · Menu Principale",
        "brand_sub": "MENU PRINCIPALE IA",
        "period_active": "PERIODO ATTIVO",
        "ui_lang": "LINGUA INTERFACCIA",
        "modules": "MODULI",
        "nav_inicio": "🏠  Home · Menu Principale",
        "nav_analisis": "📊  Analisi e Grafici",
        "nav_agente": "🎙  Agente IA (Voce e Chat)",
        "nav_registro": "➕  Registra / Modifica",
        "nav_historial": "🧾  Storico Movimenti",
        "nav_config": "⚙️  Cataloghi e Budget",
        "export_xlsx": "📥  Esporta Excel (.xlsx)",
        "kpi_ini": "SALDO INIZIALE", "kpi_ent": "ENTRATE", "kpi_sal": "USCITE", "kpi_fn": "FLUSSO NETTO", "kpi_fin": "SALDO FINALE",
        "year_full": "Anno intero", "regs_in": "{n} movimenti in {m}", "pct_of_in": "{p:.1f}% delle entrate", "margin": "Margine: {p:.1f}%", "close_of": "Chiusura {m} {y}",
        "welcome_t": "Benvenuto nel Menu Principale di Financial GPS", "welcome_d": "Scegli un modulo per registrare movimenti, inviare note vocali all'IA, consultare grafici o gestire budget.",
        "cta_voice": "🎙 Parla / Scrivi all'Agente IA",
        "c_ag_t": "🎙 Agente IA (Voce e Chat)", "c_ag_d": "Detta operazioni al microfono, carica audio o chiedi analisi in linguaggio naturale.",
        "c_an_t": "📊 Analisi e Grafici", "c_an_d": "10 viste: Saldi, Flusso 50/30/5/15, Metodi di pagamento, Categorie e Annualizzato.",
        "c_re_t": "➕ Registra Movimento", "c_re_d": "Inserimento manuale rapido di entrate, spese, risparmi o debiti.",
        "c_hi_t": "🧾 Storico Completo", "c_hi_d": "Cerca, filtra, modifica con doppio clic o elimina i record SQLite.",
        "c_cf_t": "⚙️ Cataloghi e Budget", "c_cf_d": "Personalizza categorie, metodi di pagamento e saldi iniziali.",
        "c_ex_t": "📥 Esporta Excel (.xlsx)", "c_ex_d": "Genera un file Excel con riepilogo annualizzato e tutti i movimenti.",
        "open_mod": "Apri modulo →", "export_go": "Esporta →",
        "alerts_warn": "Avvisi budget ({m} {y}): ", "alerts_ok": "Salute finanziaria ({m} {y}): Nessun avviso di scostamento.",
        "pills": ["Saldi", "Flusso", "Quota %", "Pagamenti", "Entrate", "Vita", "Non Essenz.", "Risparmio", "Debiti", "Annuale"],
        "views": ["Saldi e Movimenti", "Flusso di Cassa", "Distribuzione %", "Riepilogo per Pagamento", "Entrate", "Costo della Vita", "Non Essenziali", "Risparmio", "Debiti", "Annualizzato"],
        "rec_voice": "🎙 Registra Nota Vocale", "stop_voice": "⏹ Ferma ed Elabora", "up_audio": "📁 Carica Audio",
        "lang": "Lingua:", "reply": "Risposta:", "autosave": "Salva auto", "msg_lbl": "Messaggio / Richiesta:", "send_agent": "Invia",
        "pending_lbl": "Operazioni rilevate da confermare:", "confirm_save": "Conferma e Salva", "remove_row": "Rimuovi riga",
        "chat_greeting": "Ciao! Sono il tuo Agente Finanziario IA. Parla o scrivi per registrare movimenti o chiedere un riepilogo.",
        "col_date": "Data", "col_month": "Mese", "col_type": "Tipo", "col_cat": "Categoria", "col_mp": "Pagamento", "col_amt": "Importo", "col_desc": "Descrizione",
        "form_new": "Registra Nuovo Movimento", "form_edit": "Modifica Movimento #{id}",
        "lbl_date": "Data (GG/MM/AAAA):", "lbl_type": "Tipo:", "lbl_cat": "Categoria:", "lbl_mp": "Metodo di Pagamento:", "lbl_amt": "Importo:", "lbl_desc": "Descrizione:",
        "btn_save": "Salva", "btn_update": "Aggiorna", "btn_cancel": "Annulla",
        "health_tit": "Salute Finanziaria del Periodo", "meta_pct": "target",
        "search": "Cerca:", "all": "TUTTI", "edit_sel": "Modifica", "delete": "Elimina",
        "hist_sum": "{n} movimento/i · Totale: {s}",
        "cats_tit": "Categorie", "mps_tit": "Metodi di Pagamento", "saldos_tit": "Saldi Iniziali (Doppio clic)",
        "col_mode": "Modo", "col_ini": "Iniziale", "col_fin": "Finale", "total_yr": "TOTALE ANNUO", "gran_total": "TOTALE",
        "pct_real": "% REALE", "pct_sug": "% TARGET", "concept": "Voce",
        "chart_bal": "Saldo · {m}", "chart_comp": "Composizione Uscite", "chart_fc": "Flusso (% Reale vs Target)",
        "chart_dist": "Quota % per Metodo di Pagamento", "chart_mp": "Riepilogo per Metodo di Pagamento",
        "chart_cat": "{t} per Categoria", "chart_cat_mp": "{t} per Metodo di Pagamento",
        "chart_yr_bars": "Entrate vs Uscite Mensili", "chart_yr_line": "Andamento Saldo Finale",
        "no_data": "Nessun dato", "no_outflows": "Nessuna uscita",
    },
    "ja": {
        "app_title": "Financial GPS with AI · マスターメニュー",
        "brand_sub": "AI マスターメニュー",
        "period_active": "対象期間",
        "ui_lang": "表示言語",
        "modules": "モジュール",
        "nav_inicio": "🏠  ホーム・マスターメニュー",
        "nav_analisis": "📊  分析・グラフ",
        "nav_agente": "🎙  AIエージェント (音声・チャット)",
        "nav_registro": "➕  登録・編集",
        "nav_historial": "🧾  取引履歴",
        "nav_config": "⚙️  カテゴリ・予算",
        "export_xlsx": "📥  Excel出力 (.xlsx)",
        "kpi_ini": "期首残高", "kpi_ent": "収入", "kpi_sal": "支出", "kpi_fn": "純キャッシュフロー", "kpi_fin": "期末残高",
        "year_full": "年間", "regs_in": "{m}：{n}件", "pct_of_in": "収入の {p:.1f}%", "margin": "利益率: {p:.1f}%", "close_of": "{y}年 {m} 期末",
        "welcome_t": "Financial GPS マスターメニューへようこそ", "welcome_d": "手動登録、AIへの音声入力、グラフ分析、予算設定から機能を選択してください。",
        "cta_voice": "🎙 AIエージェントに話す / 入力する",
        "c_ag_t": "🎙 AIエージェント (音声・チャット)", "c_ag_d": "マイク録音、音声ファイル、チャットで収支登録や分析照会を行います。",
        "c_an_t": "📊 分析・グラフ", "c_an_d": "10種類のグラフ：残高、50/30/5/15キャッシュフロー、支払方法別、カテゴリ別、年間。",
        "c_re_t": "➕ 取引登録", "c_re_d": "収入・支出・貯蓄・負債をバリデーション付きで素早く手入力。",
        "c_hi_t": "🧾 取引履歴", "c_hi_d": "SQLite内の取引を検索・フィルタ・ダブルクリック編集・削除できます。",
        "c_cf_t": "⚙️ カテゴリ・予算", "c_cf_d": "カテゴリ、支払方法、月別期首残高をローカルで管理します。",
        "c_ex_t": "📥 Excel出力 (.xlsx)", "c_ex_d": "年間集計と全明細を含むExcelファイルを作成します。",
        "open_mod": "開く →", "export_go": "出力 →",
        "alerts_warn": "予算アラート ({m} {y}): ", "alerts_ok": "財務状態 ({m} {y}): 予算超過はありません。",
        "pills": ["残高", "収支", "構成比%", "支払別", "収入", "生活費", "非必須", "貯蓄", "負債", "年間"],
        "views": ["残高と収支", "キャッシュフロー要約", "支払方法別構成比", "支払方法別集計", "収入", "生活費", "非必須支出", "貯蓄", "負債", "年間集計"],
        "rec_voice": "🎙 音声録音", "stop_voice": "⏹ 停止して処理", "up_audio": "📁 音声ファイル",
        "lang": "言語:", "reply": "返信言語:", "autosave": "自動保存", "msg_lbl": "指示 / 質問:", "send_agent": "送信",
        "pending_lbl": "保存待ちの抽出データ:", "confirm_save": "確定して保存", "remove_row": "行削除",
        "chat_greeting": "こんにちは！AI財務エージェントです。音声やテキストで収支登録や集計の質問ができます。",
        "col_date": "日付", "col_month": "月", "col_type": "区分", "col_cat": "カテゴリ", "col_mp": "支払方法", "col_amt": "金額", "col_desc": "内容",
        "form_new": "新規取引登録", "form_edit": "取引 #{id} を編集中",
        "lbl_date": "日付 (DD/MM/YYYY):", "lbl_type": "区分:", "lbl_cat": "カテゴリ:", "lbl_mp": "支払方法:", "lbl_amt": "金額:", "lbl_desc": "内容:",
        "btn_save": "保存", "btn_update": "更新", "btn_cancel": "キャンセル",
        "health_tit": "期間の予算達成状況", "meta_pct": "目標",
        "search": "検索:", "all": "すべて", "edit_sel": "編集", "delete": "削除",
        "hist_sum": "{n}件 · 合計: {s}",
        "cats_tit": "カテゴリ", "mps_tit": "支払方法", "saldos_tit": "月別期首残高 (ダブルクリック)",
        "col_mode": "モード", "col_ini": "期首", "col_fin": "期末", "total_yr": "年間合計", "gran_total": "総計",
        "pct_real": "実績%", "pct_sug": "目標%", "concept": "項目",
        "chart_bal": "残高 · {m}", "chart_comp": "支出内訳", "chart_fc": "キャッシュフロー (実績 vs 目標)",
        "chart_dist": "支払方法別シェア%", "chart_mp": "支払方法別サマリー",
        "chart_cat": "{t} (カテゴリ別)", "chart_cat_mp": "{t} (支払方法別)",
        "chart_yr_bars": "月別 収入 vs 支出", "chart_yr_line": "期末残高の推移",
        "no_data": "データなし", "no_outflows": "支出データなし",
    },
    "zh": {
        "app_title": "Financial GPS with AI · 主控菜单",
        "brand_sub": "AI 主控菜单",
        "period_active": "当前期间",
        "ui_lang": "界面语言",
        "modules": "功能模块",
        "nav_inicio": "🏠  首页 · 主控菜单",
        "nav_analisis": "📊  分析与图表",
        "nav_agente": "🎙  AI 助手 (语音与对话)",
        "nav_registro": "➕  记账 / 编辑",
        "nav_historial": "🧾  交易记录",
        "nav_config": "⚙️  分类与预算",
        "export_xlsx": "📥  导出 Excel (.xlsx)",
        "kpi_ini": "期初余额", "kpi_ent": "总收入", "kpi_sal": "总支出", "kpi_fn": "净现金流", "kpi_fin": "期末余额",
        "year_full": "全年汇总", "regs_in": "{m} 共 {n} 条记录", "pct_of_in": "占收入 {p:.1f}%", "margin": "净利率: {p:.1f}%", "close_of": "{y} {m} 结余",
        "welcome_t": "欢迎使用 Financial GPS 主控菜单", "welcome_d": "选择模块即可手动记账、语音告诉 AI 助手记账、查看图表分析或调整预算。",
        "cta_voice": "🎙 立即语音 / 文字联系 AI 助手",
        "c_ag_t": "🎙 AI 助手 (语音与对话)", "c_ag_d": "支持麦克风录音、上传音频文件以及自然语言记账与财务查询。",
        "c_an_t": "📊 分析与图表", "c_an_d": "10种视图：余额、50/30/5/15 现金流、支付方式、分类明细及年度汇总。",
        "c_re_t": "➕ 手动记账", "c_re_d": "快速录入收入、支出、储蓄或债务并自动校验。",
        "c_hi_t": "🧾 交易记录", "c_hi_d": "实时搜索、筛选、双击编辑或删除 SQLite 中的交易。",
        "c_cf_t": "⚙️ 分类与预算", "c_cf_d": "本地自定义分类、支付方式和每月期初余额模式。",
        "c_ex_t": "📥 导出 Excel (.xlsx)", "c_ex_d": "生成包含年度汇总与全部明细的 Excel 工作簿。",
        "open_mod": "打开模块 →", "export_go": "导出 →",
        "alerts_warn": "预算预警 ({m} {y}): ", "alerts_ok": "财务健康 ({m} {y}): 无预算超支预警。",
        "pills": ["余额", "现金流", "占比%", "支付方式", "收入", "生活成本", "非必要", "储蓄", "债务", "年度"],
        "views": ["余额与收支", "现金流汇总", "支付方式占比", "支付方式汇总", "收入", "生活成本", "非必要支出", "储蓄", "债务", "年度汇总"],
        "rec_voice": "🎙 录制语音", "stop_voice": "⏹ 停止并识别", "up_audio": "📁 上传音频",
        "lang": "语言:", "reply": "回复语言:", "autosave": "自动保存", "msg_lbl": "指令 / 查询:", "send_agent": "发送",
        "pending_lbl": "待确认的识别交易:", "confirm_save": "确认并保存", "remove_row": "删除行",
        "chat_greeting": "你好！我是你的 AI 财务助手。支持语音或文字记账，以及随时查询收支汇总。",
        "col_date": "日期", "col_month": "月份", "col_type": "类型", "col_cat": "分类", "col_mp": "支付方式", "col_amt": "金额", "col_desc": "说明",
        "form_new": "新增交易记录", "form_edit": "正在编辑 #{id}",
        "lbl_date": "日期 (DD/MM/YYYY):", "lbl_type": "交易类型:", "lbl_cat": "分类:", "lbl_mp": "支付方式:", "lbl_amt": "金额:", "lbl_desc": "说明:",
        "btn_save": "保存记录", "btn_update": "更新记录", "btn_cancel": "取消编辑",
        "health_tit": "本期预算控制情况", "meta_pct": "目标",
        "search": "搜索:", "all": "全部", "edit_sel": "编辑选中", "delete": "删除",
        "hist_sum": "共 {n} 条 · 筛选合计: {s}",
        "cats_tit": "分类", "mps_tit": "支付方式", "saldos_tit": "期初余额 (双击)",
        "col_mode": "模式", "col_ini": "期初", "col_fin": "期末", "total_yr": "年度合计", "gran_total": "总计",
        "pct_real": "实际%", "pct_sug": "目标%", "concept": "项目",
        "chart_bal": "余额 · {m}", "chart_comp": "支出构成", "chart_fc": "现金流 (实际 vs 目标)",
        "chart_dist": "支付方式占比%", "chart_mp": "支付方式汇总",
        "chart_cat": "{t} 按分类", "chart_cat_mp": "{t} 按支付方式",
        "chart_yr_bars": "月度收入 vs 支出", "chart_yr_line": "期末余额走势",
        "no_data": "暂无数据", "no_outflows": "暂无支出",
    },
}


def _limpiar_label_plot(texto: str) -> str:
    limpio = "".join(ch for ch in str(texto) if ord(ch) <= 0x24FF and ch not in ("\ufe0f", "\u200d")).strip()
    return re.sub(r"\s+", " ", limpio) or str(texto)


def _iso_a_ddmmyyyy(fecha_iso: str) -> str:
    try:
        return dt.datetime.strptime(fecha_iso[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return str(fecha_iso)


def _cargar_ui_lang_pref() -> str:
    try:
        if os.path.isfile(PREFS_PATH):
            data = json.loads(open(PREFS_PATH, "r", encoding="utf-8").read())
            lang = data.get("ui_lang", "Español")
            if lang in UI_LANGUAGES:
                return lang
    except Exception:
        pass
    return "Español"


def _guardar_ui_lang_pref(lang_name: str) -> None:
    try:
        with open(PREFS_PATH, "w", encoding="utf-8") as f:
            json.dump({"ui_lang": lang_name}, f, ensure_ascii=False)
    except Exception:
        pass


class MenuMaestroGPSApp:
    """Ventana principal del Menú Maestro multilingüe para Financial GPS with AI."""

    def __init__(self, root: tk.Tk, db_path: Optional[str] = None):
        self.root = root
        self.root.geometry("1420x860")
        self.root.minsize(1160, 720)
        self.root.configure(bg=BG)

        # Capas desacopladas
        self.repo = RepositorioFinanciero(db_path) if db_path else RepositorioFinanciero()
        self.motor = MotorFinanciero(self.repo)
        self.cliente_ia = ClienteIA()
        self.agente = AgenteFinancieroIA(self.cliente_ia)
        self.grabador = GrabadorVoz()

        # Estado
        self.ui_lang_var = tk.StringVar(value=_cargar_ui_lang_pref())
        self.anio_datos: dict = {}
        self.editando_id: Optional[int] = None
        self.fila_ids_hist: Dict[str, int] = {}
        self.movs_pendientes_ia: List[dict] = []
        self.chat_historial: List[tuple] = []
        self._cola: queue.Queue = queue.Queue()
        self.modulo_activo = "inicio"

        mes_actual = MESES[dt.date.today().month - 1]
        anios = self.repo.obtener_anios()
        self.anio_var = tk.IntVar(value=dt.date.today().year if dt.date.today().year in anios else anios[-1])
        self.mes_var = tk.StringVar(value=mes_actual)
        self.mes_display_var = tk.StringVar()
        self.vista_key_activa = VISTAS_KEYS[0]

        # Formulario registro
        self.tipo_var = tk.StringVar(value="COSTO DE VIDA")
        self.tipo_display_var = tk.StringVar()
        self.cat_var = tk.StringVar()
        self.mp_var = tk.StringVar()
        self.imp_var = tk.StringVar()
        self.desc_var = tk.StringVar()
        self.fecha_txt_var = tk.StringVar(value=dt.date.today().strftime("%d/%m/%Y"))

        # Filtros historial
        self.filtro_txt_var = tk.StringVar()
        self.filtro_tipo_var = tk.StringVar(value="TODOS")

        # Agente IA
        self.var_voz_idioma = tk.StringVar(value="Automático")
        self.var_voz_resp = tk.StringVar(value=IDIOMAS_RESPUESTA[0])
        self.var_voz_whisper = tk.StringVar(value="base")
        self.var_voz_ia = tk.StringVar(value=OPENCODE_DEFAULT)
        self.var_voz_auto = tk.BooleanVar(value=False)
        self.var_chat_input = tk.StringVar()
        self.estado_var = tk.StringVar(value="Listo")

        self._configurar_estilos()
        self._construir_ui()
        self._cargar_y_refrescar(inicial=True)
        self.mostrar_modulo(self.modulo_activo)

        self.root.after(150, self._procesar_cola)
        self.root.after(300, self._detectar_ia_async)

    # ------------------------------------------------------------------ i18n
    def _lang(self) -> str:
        return UI_LANGUAGES.get(self.ui_lang_var.get(), "es")

    def tr(self, key: str, **kw) -> str:
        txt = STRINGS.get(self._lang(), STRINGS["es"]).get(key, STRINGS["es"].get(key, key))
        return txt.format(**kw) if kw else txt

    def tr_mes(self, mes_canon: str) -> str:
        canon_all = MESES + ["ANUALIZADO"]
        idx = canon_all.index(mes_canon) if mes_canon in canon_all else 0
        return MESES_I18N.get(self._lang(), MESES_I18N["es"])[idx]

    def tr_tipo(self, tipo_canon: str) -> str:
        return TIPOS_I18N.get(self._lang(), TIPOS_I18N["es"]).get(tipo_canon, tipo_canon)

    def cambiar_idioma_ui(self, nuevo_idioma: Optional[str] = None) -> None:
        if nuevo_idioma and nuevo_idioma in UI_LANGUAGES:
            self.ui_lang_var.set(nuevo_idioma)
        _guardar_ui_lang_pref(self.ui_lang_var.get())
        for child in list(self.root.winfo_children()):
            child.destroy()
        self._construir_ui()
        self._cargar_y_refrescar(inicial=False)
        self.mostrar_modulo(self.modulo_activo)
        self._refrescar_tabla_ia()

    # ------------------------------------------------------------------ Estilos
    def _configurar_estilos(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(".", background=BG, foreground=TEXT, fieldbackground=INPUT_BG, bordercolor=BORDER)
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 9))
        style.configure(
            "TCombobox",
            fieldbackground=INPUT_BG,
            background=CARD,
            foreground=TEXT,
            arrowcolor=TEXT,
            bordercolor=BORDER,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", INPUT_BG)],
            foreground=[("readonly", TEXT)],
            selectbackground=[("readonly", INPUT_BG)],
            selectforeground=[("readonly", TEXT)],
        )
        self.root.option_add("*TCombobox*Listbox.background", CARD)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        self.root.option_add("*TCombobox*Listbox.selectForeground", "white")

        style.configure(
            "Treeview",
            background=INPUT_BG,
            foreground=TEXT,
            fieldbackground=INPUT_BG,
            bordercolor=BORDER,
            rowheight=26,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            background=CARD,
            foreground=TEXT,
            bordercolor=BORDER,
            font=("Segoe UI", 9, "bold"),
            padding=(6, 5),
        )
        style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "#FFFFFF")])
        style.configure("Vertical.TScrollbar", background=CARD, troughcolor=PANEL, bordercolor=BORDER, arrowcolor=MUTED)
        style.configure("Horizontal.TScrollbar", background=CARD, troughcolor=PANEL, bordercolor=BORDER, arrowcolor=MUTED)

    def _btn(self, parent, text, cmd, bg=ACCENT, fg="#FFFFFF", hover=ACCENT_HI, padx=12, pady=6, anchor="center"):
        b = tk.Button(
            parent, text=text, command=cmd, bg=bg, fg=fg,
            activebackground=hover, activeforeground=fg, relief="flat", bd=0,
            cursor="hand2", font=("Segoe UI", 9, "bold"), padx=padx, pady=pady, anchor=anchor,
        )
        b._base_bg = bg
        b._hover_bg = hover
        b.bind("<Enter>", lambda _e, btn=b: btn.config(bg=btn._hover_bg))
        b.bind("<Leave>", lambda _e, btn=b: btn.config(bg=btn._base_bg))
        return b

    # --------------------------------------------------------------- Construcción UI
    def _construir_ui(self) -> None:
        self.root.title(self.tr("app_title"))

        self.sidebar = tk.Frame(self.root, bg=PANEL, width=255, highlightbackground=BORDER, highlightthickness=1)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand = tk.Frame(self.sidebar, bg=PANEL, padx=16, pady=14)
        brand.pack(fill="x")
        tk.Label(brand, text="FINANCIAL GPS", bg=PANEL, fg="#FFFFFF", font=("Segoe UI", 15, "bold"), anchor="w").pack(fill="x")
        tk.Label(brand, text=self.tr("brand_sub"), bg=PANEL, fg=OK, font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")

        tk.Frame(self.sidebar, bg=BORDER, height=1).pack(fill="x", padx=12, pady=(0, 8))

        # Selector de idioma en Sidebar
        lang_box = tk.Frame(self.sidebar, bg=CARD, padx=10, pady=8, highlightbackground=BORDER, highlightthickness=1)
        lang_box.pack(fill="x", padx=12, pady=(0, 8))
        tk.Label(lang_box, text=self.tr("ui_lang"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 4))
        self.combo_ui_lang = ttk.Combobox(
            lang_box, textvariable=self.ui_lang_var, values=list(UI_LANGUAGES.keys()), state="readonly"
        )
        self.combo_ui_lang.pack(fill="x")
        self.combo_ui_lang.bind("<<ComboboxSelected>>", lambda _e: self.cambiar_idioma_ui())

        # Selector de período
        per_box = tk.Frame(self.sidebar, bg=CARD, padx=10, pady=8, highlightbackground=BORDER, highlightthickness=1)
        per_box.pack(fill="x", padx=12, pady=(0, 10))
        tk.Label(per_box, text=self.tr("period_active"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 4))

        row_p = tk.Frame(per_box, bg=CARD)
        row_p.pack(fill="x")
        self.combo_anio = ttk.Combobox(row_p, textvariable=self.anio_var, values=self.repo.obtener_anios(), state="readonly", width=6)
        self.combo_anio.pack(side="left", padx=(0, 6))
        self.combo_anio.bind("<<ComboboxSelected>>", lambda _e: self._cargar_y_refrescar())

        meses_disp = MESES_I18N[self._lang()]
        self.mes_display_var.set(self.tr_mes(self.mes_var.get()))
        self.combo_mes = ttk.Combobox(row_p, textvariable=self.mes_display_var, values=meses_disp, state="readonly", width=13)
        self.combo_mes.pack(side="left", fill="x", expand=True)
        self.combo_mes.bind("<<ComboboxSelected>>", lambda _e: self._al_cambiar_mes_display())

        # Módulos
        tk.Label(self.sidebar, text=self.tr("modules"), bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=14, pady=(0, 4))

        self.nav_btns: Dict[str, tk.Button] = {}
        for key, label in [
            ("inicio", self.tr("nav_inicio")),
            ("analisis", self.tr("nav_analisis")),
            ("agente", self.tr("nav_agente")),
            ("registro", self.tr("nav_registro")),
            ("historial", self.tr("nav_historial")),
            ("config", self.tr("nav_config")),
        ]:
            b = self._btn(
                self.sidebar, label, lambda k=key: self.mostrar_modulo(k),
                bg=PANEL, fg=TEXT, hover=CARD_HI, padx=14, pady=8, anchor="w"
            )
            b.pack(fill="x", padx=10, pady=2)
            self.nav_btns[key] = b

        foot_sb = tk.Frame(self.sidebar, bg=PANEL, padx=12, pady=10)
        foot_sb.pack(side="bottom", fill="x")
        self.lbl_ia_badge = tk.Label(foot_sb, text="IA: ...", bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold"), pady=4)
        self.lbl_ia_badge.pack(fill="x", pady=(0, 6))
        self._btn(foot_sb, self.tr("export_xlsx"), self._exportar_excel, bg=CARD_HI, hover=ACCENT, pady=7).pack(fill="x")

        # Área derecha
        main_col = tk.Frame(self.root, bg=BG)
        main_col.pack(side="right", fill="both", expand=True)

        kpi_strip = tk.Frame(main_col, bg=BG)
        kpi_strip.pack(fill="x", padx=14, pady=(12, 8))

        self.kpi_labels: Dict[str, tk.Label] = {}
        self.kpi_sublabels: Dict[str, tk.Label] = {}
        for key, t_key, color in [
            ("saldo_inicial", "kpi_ini", TEXT),
            ("entradas", "kpi_ent", OK),
            ("salidas", "kpi_sal", DANGER),
            ("flujo_neto", "kpi_fn", CYAN),
            ("saldo_final", "kpi_fin", "#FFFFFF"),
        ]:
            card = tk.Frame(kpi_strip, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=8)
            card.pack(side="left", fill="x", expand=True, padx=4)
            tk.Label(card, text=self.tr(t_key), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
            lv = tk.Label(card, text="$ -", bg=CARD, fg=color, font=("Segoe UI", 14, "bold"), anchor="w")
            lv.pack(fill="x", pady=(2, 0))
            ls = tk.Label(card, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 8), anchor="w")
            ls.pack(fill="x")
            self.kpi_labels[key] = lv
            self.kpi_sublabels[key] = ls

        self.contenedor_vistas = tk.Frame(main_col, bg=BG)
        self.contenedor_vistas.pack(fill="both", expand=True, padx=14, pady=(0, 6))

        self.modulos = {k: tk.Frame(self.contenedor_vistas, bg=BG) for k in ("inicio", "analisis", "agente", "registro", "historial", "config")}
        self._construir_mod_inicio()
        self._construir_mod_analisis()
        self._construir_mod_agente()
        self._construir_mod_registro()
        self._construir_mod_historial()
        self._construir_mod_config()

        footer = tk.Frame(main_col, bg=PANEL, height=26, highlightbackground=BORDER, highlightthickness=1)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        tk.Label(footer, textvariable=self.estado_var, bg=PANEL, fg=MUTED, font=("Segoe UI", 8)).pack(side="left", padx=12)

    def mostrar_modulo(self, clave: str) -> None:
        self.modulo_activo = clave
        for f in self.modulos.values():
            f.pack_forget()
        self.modulos[clave].pack(fill="both", expand=True)

        for k, b in self.nav_btns.items():
            bg_sel = ACCENT if k == clave else PANEL
            b._base_bg = bg_sel
            b.config(bg=bg_sel, fg="#FFFFFF" if k == clave else TEXT)

        if clave == "analisis":
            self._refrescar_analisis()

    # -------------------------------------------------------- Módulo 1: Inicio Hub
    def _construir_mod_inicio(self) -> None:
        root_m = self.modulos["inicio"]

        banner = tk.Frame(root_m, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=18, pady=14)
        banner.pack(fill="x", pady=(2, 12))
        tk.Label(banner, text=self.tr("welcome_t"), bg=CARD, fg="#FFFFFF", font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(banner, text=self.tr("welcome_d"), bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(3, 10))
        self._btn(banner, self.tr("cta_voice"), lambda: self.mostrar_modulo("agente"), bg=OK, fg="#052E16", hover="#059669", padx=14, pady=7).pack(anchor="w")

        grid = tk.Frame(root_m, bg=BG)
        grid.pack(fill="both", expand=True)
        for c in range(3):
            grid.grid_columnconfigure(c, weight=1)
        for r in range(2):
            grid.grid_rowconfigure(r, weight=1)

        tarjetas = [
            ("c_ag_t", "c_ag_d", "agente", OK),
            ("c_an_t", "c_an_d", "analisis", ACCENT),
            ("c_re_t", "c_re_d", "registro", CYAN),
            ("c_hi_t", "c_hi_d", "historial", PURPLE),
            ("c_cf_t", "c_cf_d", "config", WARN),
            ("c_ex_t", "c_ex_d", "exportar", "#64748B"),
        ]
        for idx, (tk_t, tk_d, dest, color) in enumerate(tarjetas):
            r, c = divmod(idx, 3)
            card = tk.Frame(grid, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=16, pady=14)
            card.grid(row=r, column=c, sticky="nsew", padx=5, pady=5)
            tk.Frame(card, bg=color, height=3).pack(fill="x", pady=(0, 10))
            tk.Label(card, text=self.tr(tk_t), bg=CARD, fg="#FFFFFF", font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x")
            tk.Label(card, text=self.tr(tk_d), bg=CARD, fg=MUTED, font=("Segoe UI", 9), wraplength=300, justify="left", anchor="w").pack(fill="both", expand=True, pady=(6, 10))
            cmd = self._exportar_excel if dest == "exportar" else (lambda d=dest: self.mostrar_modulo(d))
            self._btn(card, self.tr("export_go" if dest == "exportar" else "open_mod"), cmd, bg=CARD_HI, hover=color, pady=5).pack(anchor="w")

        self.frame_inicio_alertas = tk.Frame(root_m, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, padx=14, pady=8)
        self.frame_inicio_alertas.pack(fill="x", pady=(8, 0))
        self.lbl_inicio_salud = tk.Label(self.frame_inicio_alertas, text="", bg=PANEL, fg=TEXT, font=("Segoe UI", 9), anchor="w", justify="left")
        self.lbl_inicio_salud.pack(fill="x")

    # ---------------------------------------------------- Módulo 2: Análisis y Gráficos
    def _construir_mod_analisis(self) -> None:
        root_m = self.modulos["analisis"]

        pills = tk.Frame(root_m, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        pills.pack(fill="x", pady=(0, 6))
        self.pill_btns: Dict[str, tk.Button] = {}
        pill_txts = STRINGS.get(self._lang(), STRINGS["es"])["pills"]
        for corto, key_canon in zip(pill_txts, VISTAS_KEYS):
            b = self._btn(pills, corto, lambda v=key_canon: self._seleccionar_vista_analisis(v), bg=CARD, fg=TEXT, hover=ACCENT, padx=8, pady=5)
            b.pack(side="left", padx=2, pady=3)
            self.pill_btns[key_canon] = b

        paned = tk.PanedWindow(root_m, orient=tk.VERTICAL, bg=BG, sashwidth=6, sashrelief="flat", bd=0)
        paned.pack(fill="both", expand=True)

        frame_fig = tk.Frame(paned, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        self.fig = Figure(figsize=(8.8, 3.9), dpi=100, facecolor=CARD)
        self.canvas = FigureCanvasTkAgg(self.fig, master=frame_fig)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=4, pady=4)
        paned.add(frame_fig, minsize=250, stretch="always")

        frame_tbl = tk.Frame(paned, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        self.lbl_tbl_titulo = tk.Label(frame_tbl, text="", bg=CARD, fg="#FFFFFF", font=("Segoe UI", 10, "bold"), anchor="w")
        self.lbl_tbl_titulo.pack(fill="x", padx=10, pady=(6, 4))

        wrap = tk.Frame(frame_tbl, bg=CARD)
        wrap.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.tree_reporte = ttk.Treeview(wrap, show="headings")
        sb_y = ttk.Scrollbar(wrap, orient="vertical", command=self.tree_reporte.yview)
        sb_x = ttk.Scrollbar(wrap, orient="horizontal", command=self.tree_reporte.xview)
        self.tree_reporte.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)
        self.tree_reporte.grid(row=0, column=0, sticky="nsew")
        sb_y.grid(row=0, column=1, sticky="ns")
        sb_x.grid(row=1, column=0, sticky="ew")
        wrap.grid_rowconfigure(0, weight=1)
        wrap.grid_columnconfigure(0, weight=1)
        self.tree_reporte.tag_configure("total", background="#1E293B", foreground="#FFFFFF", font=("Segoe UI", 9, "bold"))
        paned.add(frame_tbl, minsize=180, stretch="always")

    # ---------------------------------------------------- Módulo 3: Agente IA Multimodal
    def _construir_mod_agente(self) -> None:
        root_m = self.modulos["agente"]

        top_v = tk.Frame(root_m, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        top_v.pack(fill="x", pady=(0, 6))

        self.btn_voz_grabar = self._btn(top_v, self.tr("rec_voice"), self._toggle_grabacion_agente, bg=OK, fg="#052E16", hover="#059669", padx=12, pady=5)
        self.btn_voz_grabar.pack(side="left", padx=(0, 6))

        self.btn_voz_audio = self._btn(top_v, self.tr("up_audio"), self._subir_audio_agente, bg=ACCENT, hover=ACCENT_HI, padx=10, pady=5)
        self.btn_voz_audio.pack(side="left", padx=(0, 10))

        tk.Label(top_v, text=self.tr("lang"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 4))
        ttk.Combobox(top_v, textvariable=self.var_voz_idioma, values=list(IDIOMAS_AUDIO.keys()), state="readonly", width=13).pack(side="left", padx=(0, 8))

        tk.Label(top_v, text=self.tr("reply"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 4))
        ttk.Combobox(top_v, textvariable=self.var_voz_resp, values=IDIOMAS_RESPUESTA, state="readonly", width=18).pack(side="left", padx=(0, 8))

        tk.Label(top_v, text="Whisper:", bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 4))
        ttk.Combobox(top_v, textvariable=self.var_voz_whisper, values=MODELOS_WHISPER, state="readonly", width=7).pack(side="left", padx=(0, 8))

        tk.Label(top_v, text="IA:", bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 4))
        self.combo_voz_ia = ttk.Combobox(top_v, textvariable=self.var_voz_ia, values=[OPENCODE_DEFAULT, OLLAMA_DEFAULT], width=20)
        self.combo_voz_ia.pack(side="left", padx=(0, 8))

        tk.Checkbutton(
            top_v, text=self.tr("autosave"), variable=self.var_voz_auto, bg=CARD, fg=TEXT,
            selectcolor=INPUT_BG, activebackground=CARD, activeforeground=TEXT, font=("Segoe UI", 8, "bold")
        ).pack(side="left")

        paned = tk.PanedWindow(root_m, orient=tk.VERTICAL, bg=BG, sashwidth=6, sashrelief="flat", bd=0)
        paned.pack(fill="both", expand=True)

        chat_card = tk.Frame(paned, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=8, pady=8)
        paned.add(chat_card, minsize=200, stretch="always")

        chat_wrap = tk.Frame(chat_card, bg=CARD)
        chat_wrap.pack(fill="both", expand=True, pady=(0, 6))
        self.txt_chat = tk.Text(
            chat_wrap, wrap="word", bg=INPUT_BG, fg=TEXT, insertbackground=TEXT,
            relief="flat", highlightbackground=BORDER, highlightthickness=1, font=("Segoe UI", 9),
            padx=10, pady=8, state=tk.DISABLED
        )
        sb_ch = ttk.Scrollbar(chat_wrap, orient="vertical", command=self.txt_chat.yview)
        self.txt_chat.configure(yscrollcommand=sb_ch.set)
        self.txt_chat.pack(side="left", fill="both", expand=True)
        sb_ch.pack(side="right", fill="y")
        self.txt_chat.tag_configure("user", foreground="#38BDF8", font=("Segoe UI", 9, "bold"))
        self.txt_chat.tag_configure("agent", foreground=OK, font=("Segoe UI", 9, "bold"))
        self.txt_chat.tag_configure("sys", foreground=WARN, font=("Segoe UI", 8, "italic"))

        if not self.chat_historial:
            self.chat_historial.append(("agent", self.tr("chat_greeting")))
        self._reconstruir_chat_widget()

        inp_row = tk.Frame(chat_card, bg=CARD)
        inp_row.pack(fill="x")
        tk.Label(inp_row, text=self.tr("msg_lbl"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 6))
        ent = tk.Entry(inp_row, textvariable=self.var_chat_input, bg=INPUT_BG, fg=TEXT, insertbackground=TEXT, relief="flat", highlightbackground=BORDER, highlightthickness=1, font=("Segoe UI", 10))
        ent.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 6))
        ent.bind("<Return>", lambda _e: self._enviar_texto_agente())
        self.btn_chat_enviar = self._btn(inp_row, self.tr("send_agent"), self._enviar_texto_agente, bg=ACCENT, hover=ACCENT_HI, padx=12, pady=4)
        self.btn_chat_enviar.pack(side="left")

        prev_card = tk.Frame(paned, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=8, pady=8)
        paned.add(prev_card, minsize=180, stretch="always")

        hdr_p = tk.Frame(prev_card, bg=CARD)
        hdr_p.pack(fill="x", pady=(0, 6))
        tk.Label(hdr_p, text=self.tr("pending_lbl"), bg=CARD, fg="#FFFFFF", font=("Segoe UI", 9, "bold")).pack(side="left")
        self._btn(hdr_p, self.tr("confirm_save"), self._confirmar_pendientes_ia, bg=OK, fg="#052E16", hover="#059669", padx=10, pady=4).pack(side="right", padx=(6, 0))
        self._btn(hdr_p, self.tr("remove_row"), self._quitar_pendiente_ia, bg=DANGER, hover="#DC2626", padx=8, pady=4).pack(side="right")

        wrap_tv = tk.Frame(prev_card, bg=CARD)
        wrap_tv.pack(fill="both", expand=True)
        cols = ("fecha", "tipo", "concepto", "medio_pago", "importe", "descripcion")
        self.tree_ia = ttk.Treeview(wrap_tv, columns=cols, show="headings")
        for cid, tit_k, w, anc in [
            ("fecha", "col_date", 95, "center"),
            ("tipo", "col_type", 150, "w"),
            ("concepto", "col_cat", 220, "w"),
            ("medio_pago", "col_mp", 110, "center"),
            ("importe", "col_amt", 110, "e"),
            ("descripcion", "col_desc", 240, "w"),
        ]:
            self.tree_ia.heading(cid, text=self.tr(tit_k))
            self.tree_ia.column(cid, width=w, anchor=anc)
        sb_tv = ttk.Scrollbar(wrap_tv, orient="vertical", command=self.tree_ia.yview)
        self.tree_ia.configure(yscrollcommand=sb_tv.set)
        self.tree_ia.pack(side="left", fill="both", expand=True)
        sb_tv.pack(side="right", fill="y")

    # ------------------------------------------------ Módulo 4: Registrar / Editar Manual
    def _construir_mod_registro(self) -> None:
        root_m = self.modulos["registro"]
        cols_wrap = tk.Frame(root_m, bg=BG)
        cols_wrap.pack(fill="both", expand=True)
        cols_wrap.grid_columnconfigure(0, weight=1)
        cols_wrap.grid_columnconfigure(1, weight=1)
        cols_wrap.grid_rowconfigure(0, weight=1)

        form_card = tk.Frame(cols_wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=20, pady=16)
        form_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        tit_form = self.tr("form_edit", id=self.editando_id) if self.editando_id else self.tr("form_new")
        self.lbl_form_tit = tk.Label(form_card, text=tit_form, bg=CARD, fg=WARN if self.editando_id else "#FFFFFF", font=("Segoe UI", 12, "bold"), anchor="w")
        self.lbl_form_tit.pack(fill="x", pady=(0, 12))

        tk.Label(form_card, text=self.tr("lbl_date"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        if DateEntry is not None:
            self.cal_fecha = DateEntry(
                form_card, date_pattern="dd/mm/yyyy", background=ACCENT, foreground="#FFFFFF",
                borderwidth=1, headersbackground=CARD, headersforeground=TEXT, selectbackground=ACCENT,
                normalbackground=INPUT_BG, normalforeground=TEXT, weekendbackground=PANEL, weekendforeground=MUTED,
                font=("Segoe UI", 10),
            )
            self.cal_fecha.pack(fill="x", pady=(2, 10), ipady=3)
        else:
            self.cal_fecha = None
            tk.Entry(form_card, textvariable=self.fecha_txt_var, bg=INPUT_BG, fg=TEXT, insertbackground=TEXT, relief="flat", highlightbackground=BORDER, highlightthickness=1, font=("Segoe UI", 10)).pack(fill="x", pady=(2, 10), ipady=5)

        tk.Label(form_card, text=self.tr("lbl_type"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tipos_disp = [self.tr_tipo(t) for t in TIPOS_MOVIMIENTO]
        self.tipo_display_var.set(self.tr_tipo(self.tipo_var.get()))
        cb_t = ttk.Combobox(form_card, textvariable=self.tipo_display_var, values=tipos_disp, state="readonly", font=("Segoe UI", 10))
        cb_t.pack(fill="x", pady=(2, 10), ipady=2)
        cb_t.bind("<<ComboboxSelected>>", lambda _e: self._al_cambiar_tipo_display())

        tk.Label(form_card, text=self.tr("lbl_cat"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.combo_cat = ttk.Combobox(form_card, textvariable=self.cat_var, state="readonly", font=("Segoe UI", 10))
        self.combo_cat.pack(fill="x", pady=(2, 10), ipady=2)

        tk.Label(form_card, text=self.tr("lbl_mp"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.combo_mp = ttk.Combobox(form_card, textvariable=self.mp_var, state="readonly", font=("Segoe UI", 10))
        self.combo_mp.pack(fill="x", pady=(2, 10), ipady=2)

        tk.Label(form_card, text=self.tr("lbl_amt"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        ent_imp = tk.Entry(form_card, textvariable=self.imp_var, bg=INPUT_BG, fg=TEXT, insertbackground=TEXT, relief="flat", highlightbackground=BORDER, highlightthickness=1, font=("Segoe UI", 11, "bold"))
        ent_imp.pack(fill="x", pady=(2, 10), ipady=6)
        ent_imp.bind("<Return>", lambda _e: self._guardar_movimiento_manual())

        tk.Label(form_card, text=self.tr("lbl_desc"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        ent_desc = tk.Entry(form_card, textvariable=self.desc_var, bg=INPUT_BG, fg=TEXT, insertbackground=TEXT, relief="flat", highlightbackground=BORDER, highlightthickness=1, font=("Segoe UI", 10))
        ent_desc.pack(fill="x", pady=(2, 14), ipady=6)
        ent_desc.bind("<Return>", lambda _e: self._guardar_movimiento_manual())

        self.btn_guardar = self._btn(
            form_card, self.tr("btn_update" if self.editando_id else "btn_save"),
            self._guardar_movimiento_manual, bg=ACCENT if self.editando_id else OK,
            fg="#FFFFFF" if self.editando_id else "#052E16", hover="#059669", pady=9
        )
        self.btn_guardar.pack(fill="x")
        self.btn_cancelar_ed = self._btn(form_card, self.tr("btn_cancel"), self._limpiar_form, bg="#475569", hover="#64748B", pady=6)
        if self.editando_id:
            self.btn_cancelar_ed.pack(fill="x", pady=(6, 0))

        salud_card = tk.Frame(cols_wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=20, pady=16)
        salud_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        tk.Label(salud_card, text=self.tr("health_tit"), bg=CARD, fg="#FFFFFF", font=("Segoe UI", 12, "bold"), anchor="w").pack(fill="x", pady=(0, 12))
        self.frame_salud = tk.Frame(salud_card, bg=CARD)
        self.frame_salud.pack(fill="both", expand=True)

    # -------------------------------------------------------- Módulo 5: Historial
    def _construir_mod_historial(self) -> None:
        root_m = self.modulos["historial"]

        barra = tk.Frame(root_m, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        barra.pack(fill="x", pady=(0, 8))

        tk.Label(barra, text=self.tr("search"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 4))
        ent_b = tk.Entry(barra, textvariable=self.filtro_txt_var, bg=INPUT_BG, fg=TEXT, insertbackground=TEXT, relief="flat", highlightbackground=BORDER, highlightthickness=1, width=26)
        ent_b.pack(side="left", padx=(0, 10), ipady=4)
        self.filtro_txt_var.trace_add("write", lambda *_: self._refrescar_historial())

        tk.Label(barra, text=self.tr("lbl_type"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 4))
        opts_ft = [self.tr("all")] + [self.tr_tipo(t) for t in TIPOS_MOVIMIENTO]
        self.filtro_tipo_disp_var = tk.StringVar(value=self.tr("all") if self.filtro_tipo_var.get() == "TODOS" else self.tr_tipo(self.filtro_tipo_var.get()))
        cb_ft = ttk.Combobox(barra, textvariable=self.filtro_tipo_disp_var, values=opts_ft, state="readonly", width=20)
        cb_ft.pack(side="left", padx=(0, 10))
        cb_ft.bind("<<ComboboxSelected>>", lambda _e: self._al_cambiar_filtro_tipo())

        self._btn(barra, self.tr("edit_sel"), self._editar_sel_hist, bg=ACCENT, hover=ACCENT_HI, padx=10, pady=5).pack(side="right", padx=(6, 0))
        self._btn(barra, self.tr("delete"), self._eliminar_sel_hist, bg=DANGER, hover="#DC2626", padx=10, pady=5).pack(side="right")

        wrap = tk.Frame(root_m, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        wrap.pack(fill="both", expand=True)

        cols = ("fecha", "mes", "tipo", "concepto", "descripcion", "medio_pago", "importe")
        self.tree_hist = ttk.Treeview(wrap, columns=cols, show="headings")
        for c, tk_h, w, anc in [
            ("fecha", "col_date", 95, "center"),
            ("mes", "col_month", 95, "center"),
            ("tipo", "col_type", 155, "w"),
            ("concepto", "col_cat", 215, "w"),
            ("descripcion", "col_desc", 230, "w"),
            ("medio_pago", "col_mp", 110, "center"),
            ("importe", "col_amt", 115, "e"),
        ]:
            self.tree_hist.heading(c, text=self.tr(tk_h))
            self.tree_hist.column(c, width=w, anchor=anc)
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree_hist.yview)
        self.tree_hist.configure(yscrollcommand=sb.set)
        self.tree_hist.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree_hist.bind("<Double-1>", lambda _e: self._editar_sel_hist())

        self.lbl_hist_sum = tk.Label(root_m, text="", bg=BG, fg=MUTED, font=("Segoe UI", 9, "bold"), anchor="e")
        self.lbl_hist_sum.pack(fill="x", pady=(6, 2))

    # ---------------------------------------------------- Módulo 6: Catálogos y Presupuestos
    def _construir_mod_config(self) -> None:
        root_m = self.modulos["config"]
        root_m.grid_columnconfigure(0, weight=1)
        root_m.grid_columnconfigure(1, weight=1)
        root_m.grid_columnconfigure(2, weight=1)
        root_m.grid_rowconfigure(0, weight=1)

        p1 = tk.Frame(root_m, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=12)
        p1.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        tk.Label(p1, text=self.tr("cats_tit"), bg=CARD, fg="#FFFFFF", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 8))
        self.cfg_tipo_var = tk.StringVar(value=TIPOS_MOVIMIENTO[0])
        self.cfg_tipo_disp_var = tk.StringVar(value=self.tr_tipo(TIPOS_MOVIMIENTO[0]))
        cb = ttk.Combobox(p1, textvariable=self.cfg_tipo_disp_var, values=[self.tr_tipo(t) for t in TIPOS_MOVIMIENTO], state="readonly")
        cb.pack(fill="x", pady=(0, 8))
        cb.bind("<<ComboboxSelected>>", lambda _e: self._al_cambiar_cfg_tipo())
        self.list_cats = tk.Listbox(p1, bg=INPUT_BG, fg=TEXT, selectbackground=ACCENT, relief="flat", highlightbackground=BORDER, highlightthickness=1)
        self.list_cats.pack(fill="both", expand=True, pady=(0, 8))
        r1 = tk.Frame(p1, bg=CARD)
        r1.pack(fill="x")
        self.new_cat_var = tk.StringVar()
        tk.Entry(r1, textvariable=self.new_cat_var, bg=INPUT_BG, fg=TEXT, insertbackground=TEXT, relief="flat").pack(side="left", fill="x", expand=True, ipady=4, padx=(0, 6))
        self._btn(r1, "+", self._add_cat, bg=OK, fg="#052E16", padx=10, pady=4).pack(side="left", padx=(0, 4))
        self._btn(r1, self.tr("remove_row"), self._del_cat, bg=DANGER, padx=8, pady=4).pack(side="left")

        p2 = tk.Frame(root_m, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=12)
        p2.grid(row=0, column=1, sticky="nsew", padx=3)
        tk.Label(p2, text=self.tr("mps_tit"), bg=CARD, fg="#FFFFFF", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 8))
        self.list_mps = tk.Listbox(p2, bg=INPUT_BG, fg=TEXT, selectbackground=ACCENT, relief="flat", highlightbackground=BORDER, highlightthickness=1)
        self.list_mps.pack(fill="both", expand=True, pady=(0, 8))
        r2 = tk.Frame(p2, bg=CARD)
        r2.pack(fill="x")
        self.new_mp_var = tk.StringVar()
        tk.Entry(r2, textvariable=self.new_mp_var, bg=INPUT_BG, fg=TEXT, insertbackground=TEXT, relief="flat").pack(side="left", fill="x", expand=True, ipady=4, padx=(0, 6))
        self._btn(r2, "+", self._add_mp, bg=OK, fg="#052E16", padx=10, pady=4).pack(side="left", padx=(0, 4))
        self._btn(r2, self.tr("remove_row"), self._del_mp, bg=DANGER, padx=8, pady=4).pack(side="left")

        p3 = tk.Frame(root_m, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=12)
        p3.grid(row=0, column=2, sticky="nsew", padx=(6, 0))
        tk.Label(p3, text=self.tr("saldos_tit"), bg=CARD, fg="#FFFFFF", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 8))
        self.tree_saldos = ttk.Treeview(p3, columns=("mes", "modo", "ini", "fin"), show="headings")
        for c, tk_h, w, anc in [("mes", "col_month", 90, "w"), ("modo", "col_mode", 65, "center"), ("ini", "col_ini", 90, "e"), ("fin", "col_fin", 90, "e")]:
            self.tree_saldos.heading(c, text=self.tr(tk_h))
            self.tree_saldos.column(c, width=w, anchor=anc)
        self.tree_saldos.pack(fill="both", expand=True)
        self.tree_saldos.bind("<Double-1>", lambda _e: self._editar_saldo_dialog())

    # ------------------------------------------------------------ Refresco de datos
    def _al_cambiar_mes_display(self) -> None:
        disp = self.mes_display_var.get()
        meses_loc = MESES_I18N[self._lang()]
        canon_all = MESES + ["ANUALIZADO"]
        if disp in meses_loc:
            self.mes_var.set(canon_all[meses_loc.index(disp)])
        self._al_cambiar_mes()

    def _al_cambiar_tipo_display(self) -> None:
        disp = self.tipo_display_var.get()
        for t in TIPOS_MOVIMIENTO:
            if self.tr_tipo(t) == disp:
                self.tipo_var.set(t)
                break
        self._actualizar_cats_form()

    def _al_cambiar_filtro_tipo(self) -> None:
        disp = self.filtro_tipo_disp_var.get()
        if disp == self.tr("all"):
            self.filtro_tipo_var.set("TODOS")
        else:
            for t in TIPOS_MOVIMIENTO:
                if self.tr_tipo(t) == disp:
                    self.filtro_tipo_var.set(t)
                    break
        self._refrescar_historial()

    def _al_cambiar_cfg_tipo(self) -> None:
        disp = self.cfg_tipo_disp_var.get()
        for t in TIPOS_MOVIMIENTO:
            if self.tr_tipo(t) == disp:
                self.cfg_tipo_var.set(t)
                break
        self._refrescar_config_tab()

    def _cargar_y_refrescar(self, inicial: bool = False) -> None:
        anio = int(self.anio_var.get())
        self.anio_datos = self.motor.calcular_anio_completo(anio)
        if inicial and self.mes_var.get() != "ANUALIZADO":
            ms = self.anio_datos["meses"]
            if ms[self.mes_var.get()]["num_movimientos"] == 0:
                con_datos = [m for m in MESES if ms[m]["num_movimientos"] > 0]
                if con_datos:
                    self.mes_var.set(con_datos[-1])

        self.mes_display_var.set(self.tr_mes(self.mes_var.get()))
        self._actualizar_cats_form()
        mps = self.repo.obtener_medios_pago()
        self.combo_mp["values"] = mps
        if mps and self.mp_var.get() not in mps:
            self.mp_var.set(mps[0])
        self.combo_anio["values"] = self.repo.obtener_anios()

        self._refrescar_kpis_y_salud()
        self._refrescar_historial()
        self._refrescar_config_tab()
        if self.modulo_activo == "analisis":
            self._refrescar_analisis()

    def _actualizar_cats_form(self) -> None:
        cats = self.repo.obtener_categorias(self.tipo_var.get())
        self.combo_cat["values"] = cats
        if cats and self.cat_var.get() not in cats:
            self.cat_var.set(cats[0])

    def _periodo_actual(self) -> dict:
        m = self.mes_var.get()
        if m == "ANUALIZADO" or self.vista_key_activa == "Anualizado":
            return self.anio_datos["anual"]
        return self.anio_datos["meses"][m]

    def _al_cambiar_mes(self) -> None:
        if self.mes_var.get() == "ANUALIZADO":
            self.vista_key_activa = "Anualizado"
        elif self.vista_key_activa == "Anualizado":
            self.vista_key_activa = "Saldos y Movimientos"
        self._refrescar_kpis_y_salud()
        self._refrescar_historial()
        if self.modulo_activo == "analisis":
            self._refrescar_analisis()

    def _seleccionar_vista_analisis(self, vista_key: str) -> None:
        self.vista_key_activa = vista_key
        if vista_key == "Anualizado":
            self.mes_var.set("ANUALIZADO")
        elif self.mes_var.get() == "ANUALIZADO":
            con_datos = [m for m in MESES if self.anio_datos["meses"][m]["num_movimientos"] > 0]
            self.mes_var.set(con_datos[-1] if con_datos else MESES[dt.date.today().month - 1])
        self.mes_display_var.set(self.tr_mes(self.mes_var.get()))
        self._refrescar_kpis_y_salud()
        self._refrescar_analisis()

    def _refrescar_kpis_y_salud(self) -> None:
        d = self._periodo_actual()
        mes_loc = self.tr_mes(d["mes"])
        self.kpi_labels["saldo_inicial"].config(text=fmt_moneda(d["saldo_inicial"]))
        self.kpi_sublabels["saldo_inicial"].config(text=self.tr("year_full") if d["mes"] == "ANUALIZADO" else d.get("modo_saldo", "AUTO"))

        self.kpi_labels["entradas"].config(text=fmt_moneda(d["entradas"]))
        self.kpi_sublabels["entradas"].config(text=self.tr("regs_in", n=d["num_movimientos"], m=mes_loc))

        self.kpi_labels["salidas"].config(text=fmt_moneda(d["salidas"]))
        pct_s = (d["salidas"] / d["entradas"] * 100) if d["entradas"] else 0.0
        self.kpi_sublabels["salidas"].config(text=self.tr("pct_of_in", p=pct_s))

        fn = d["flujo_neto"]
        self.kpi_labels["flujo_neto"].config(text=fmt_moneda(fn), fg=OK if fn >= 0 else DANGER)
        pct_fn = (fn / d["entradas"] * 100) if d["entradas"] else 0.0
        self.kpi_sublabels["flujo_neto"].config(text=self.tr("margin", p=pct_fn))

        sf = d["saldo_final"]
        self.kpi_labels["saldo_final"].config(text=fmt_moneda(sf), fg="#FFFFFF" if sf >= 0 else DANGER)
        self.kpi_sublabels["saldo_final"].config(text=self.tr("close_of", m=mes_loc, y=d["anio"]))

        if d["alertas"]:
            self.lbl_inicio_salud.config(text=self.tr("alerts_warn", m=mes_loc, y=d["anio"]) + " | ".join(d["alertas"]), fg=WARN)
        else:
            self.lbl_inicio_salud.config(text=self.tr("alerts_ok", m=mes_loc, y=d["anio"]), fg=OK)

        for w in self.frame_salud.winfo_children():
            w.destroy()
        for f in d["filas_flujo"]:
            c = f["concepto"]
            real, sug = f["pct_real"] * 100, f["pct_sugerido"] * 100
            row = tk.Frame(self.frame_salud, bg=CARD)
            row.pack(fill="x", pady=5)
            tk.Label(row, text=self.tr_tipo(c), bg=CARD, fg=TEXT, font=("Segoe UI", 9, "bold"), width=22, anchor="w").pack(side="left")
            tk.Label(row, text=fmt_moneda(f["importe"]), bg=CARD, fg=MUTED, font=("Segoe UI", 9), width=14, anchor="e").pack(side="left")
            col = OK
            if c in ("COSTO DE VIDA", "COSTOS NO ESENCIALES", "DEUDA") and real > sug and d["entradas"] > 0:
                col = DANGER
            elif c == "AHORRO" and real < sug and d["entradas"] > 0:
                col = WARN
            elif c == "FLUJO NETO" and real < 0:
                col = DANGER
            tk.Label(row, text=f"{real:5.1f}%  ({self.tr('meta_pct')} {sug:4.0f}%)", bg=CARD, fg=col, font=("Segoe UI", 9, "bold"), anchor="e").pack(side="right")

    # ------------------------------------------------------------ Render Análisis
    def _config_tabla(self, cols, filas) -> None:
        self.tree_reporte.delete(*self.tree_reporte.get_children())
        self.tree_reporte["columns"] = [c[0] for c in cols]
        for cid, tit, w, anc in cols:
            self.tree_reporte.heading(cid, text=tit)
            self.tree_reporte.column(cid, width=w, anchor=anc, minwidth=60)
        for vals, tag in filas:
            self.tree_reporte.insert("", "end", values=vals, tags=(tag,) if tag else ())

    def _estilizar_ax(self, ax) -> None:
        ax.set_facecolor(INPUT_BG)
        ax.tick_params(colors=TEXT, labelsize=8)
        for sp in ax.spines.values():
            sp.set_color(BORDER)
        ax.title.set_color("#FFFFFF")
        ax.title.set_fontsize(10)
        ax.title.set_fontweight("bold")
        ax.yaxis.grid(True, color=BORDER, linestyle="--", alpha=0.35)
        ax.set_axisbelow(True)

    def _fmt_eje(self, ax, horiz: bool = False) -> None:
        fmt = mticker.FuncFormatter(
            lambda x, _p: f"${x / 1e6:.1f}M" if abs(x) >= 1e6 else (f"${x / 1e3:.0f}k" if abs(x) >= 1e3 else f"${x:.0f}")
        )
        if horiz:
            ax.xaxis.set_major_formatter(fmt)
            ax.xaxis.grid(True, color=BORDER, linestyle="--", alpha=0.35)
            ax.yaxis.grid(False)
        else:
            ax.yaxis.set_major_formatter(fmt)

    def _refrescar_analisis(self) -> None:
        vista_key = self.vista_key_activa
        for v, b in self.pill_btns.items():
            sel = v == vista_key
            b._base_bg = ACCENT if sel else CARD
            b.config(bg=b._base_bg, fg="#FFFFFF" if sel else TEXT)

        d = self._periodo_actual()
        vista_loc = STRINGS.get(self._lang(), STRINGS["es"])["views"][VISTAS_KEYS.index(vista_key)]
        self.lbl_tbl_titulo.config(text=f"{vista_loc} · {self.tr_mes(d['mes'])} {d['anio']}")
        self.fig.clear()

        if vista_key == "Saldos y Movimientos":
            self._plot_saldos(d)
        elif vista_key == "Flujo de Caja Resumido":
            self._plot_flujo(d)
        elif vista_key == "Distribución de los Movimientos":
            self._plot_dist(d)
        elif vista_key == "Resumen por Medios de Pago":
            self._plot_resumen_mp(d)
        elif vista_key in VISTA_A_TIPO:
            self._plot_categoria(d, VISTA_A_TIPO[vista_key])
        elif vista_key == "Anualizado":
            self._plot_anualizado()

        self.fig.tight_layout(pad=1.5)
        self.canvas.draw()

    def _plot_saldos(self, d: dict) -> None:
        ax1, ax2 = self.fig.add_subplot(121), self.fig.add_subplot(122)
        self._estilizar_ax(ax1); self._estilizar_ax(ax2)
        ets = [self.tr("col_ini"), self.tr("kpi_ent"), self.tr("kpi_sal"), self.tr("col_fin")]
        vals = [d["saldo_inicial"], d["entradas"], d["salidas"], d["saldo_final"]]
        ax1.bar(ets, vals, color=["#64748B", OK, DANGER, ACCENT], width=0.55)
        self._fmt_eje(ax1)
        ax1.set_title(self.tr("chart_bal", m=self.tr_mes(d["mes"])))

        t_sal = ["COSTO DE VIDA", "COSTOS NO ESENCIALES", "AHORRO", "DEUDA"]
        pares = [(self.tr_tipo(t), d["totales_tipo"][t], COLOR_TIPO[t]) for t in t_sal if d["totales_tipo"][t] > 0]
        if pares:
            ax2.pie([p[1] for p in pares], labels=[p[0] for p in pares], colors=[p[2] for p in pares],
                    autopct="%1.1f%%", startangle=90, wedgeprops={"width": 0.45, "edgecolor": CARD},
                    textprops={"color": TEXT, "fontsize": 8})
        else:
            ax2.text(0.5, 0.5, self.tr("no_outflows"), ha="center", va="center", color=MUTED)
            ax2.set_xticks([]); ax2.set_yticks([])
        ax2.set_title(self.tr("chart_comp"))

        self._config_tabla(
            [("c", self.tr("concept"), 220, "w"), ("m", self.tr("col_amt"), 150, "e")],
            [
                ((self.tr("kpi_ini"), fmt_moneda(d["saldo_inicial"])), ""),
                ((self.tr("kpi_ent"), fmt_moneda(d["entradas"])), ""),
                ((self.tr("kpi_sal"), fmt_moneda(d["salidas"])), ""),
                ((self.tr("kpi_fn"), fmt_moneda(d["flujo_neto"])), "total"),
                ((self.tr("kpi_fin"), fmt_moneda(d["saldo_final"])), "total"),
            ],
        )

    def _plot_flujo(self, d: dict) -> None:
        ax = self.fig.add_subplot(111)
        self._estilizar_ax(ax)
        filas = [f for f in d["filas_flujo"] if f["concepto"] != "INGRESOS"]
        ets = [self.tr_tipo(f["concepto"]) for f in filas]
        x = list(range(len(ets)))
        ax.bar([i - 0.17 for i in x], [f["pct_real"] * 100 for f in filas], width=0.34, label=self.tr("pct_real"), color=ACCENT)
        ax.bar([i + 0.17 for i in x], [f["pct_sugerido"] * 100 for f in filas], width=0.34, label=self.tr("pct_sug"), color="#475569")
        ax.set_xticks(x); ax.set_xticklabels(ets, fontsize=8)
        ax.yaxis.set_major_formatter(mticker.PercentFormatter())
        ax.set_title(self.tr("chart_fc"))
        ax.legend(facecolor=CARD, edgecolor=BORDER, labelcolor=TEXT, fontsize=8)

        self._config_tabla(
            [("c", self.tr("concept"), 200, "w"), ("i", self.tr("col_amt"), 140, "e"), ("r", self.tr("pct_real"), 100, "e"), ("s", self.tr("pct_sug"), 100, "e")],
            [((self.tr_tipo(f["concepto"]), fmt_moneda(f["importe"]), fmt_pct(f["pct_real"]), fmt_pct(f["pct_sugerido"])), "total" if f["concepto"] == "FLUJO NETO" else "") for f in d["filas_flujo"]],
        )

    def _plot_dist(self, d: dict) -> None:
        ax = self.fig.add_subplot(111)
        self._estilizar_ax(ax)
        activos = [(r, d["filas_dist_mp"][i]) for i, r in enumerate(d["filas_resumen_mp"]) if any(abs(r[t]) > 0.001 for t in TIPOS_MOVIMIENTO)]
        if activos:
            mps = [_limpiar_label_plot(x[1]["medio_pago"]) for x in activos]
            x = list(range(len(mps)))
            w = 0.72 / len(TIPOS_MOVIMIENTO)
            for idx, t in enumerate(TIPOS_MOVIMIENTO):
                ax.bar([i - 0.36 + w * (idx + 0.5) for i in x], [r[1][t] * 100 for r in activos], width=w, label=self.tr_tipo(t), color=COLOR_TIPO[t])
            ax.set_xticks(x); ax.set_xticklabels(mps, fontsize=8)
            ax.yaxis.set_major_formatter(mticker.PercentFormatter())
            ax.legend(facecolor=CARD, edgecolor=BORDER, labelcolor=TEXT, fontsize=7, ncol=3)
        else:
            ax.text(0.5, 0.5, self.tr("no_data"), ha="center", va="center", color=MUTED)
        ax.set_title(self.tr("chart_dist"))

        self._config_tabla(
            [("mp", self.tr("col_mp"), 120, "w")] + [(t, self.tr_tipo(t), 105, "e") for t in TIPOS_MOVIMIENTO + ["FLUJO NETO"]],
            [((r["medio_pago"], fmt_pct(r["INGRESOS"]), fmt_pct(r["COSTO DE VIDA"]), fmt_pct(r["COSTOS NO ESENCIALES"]), fmt_pct(r["AHORRO"]), fmt_pct(r["DEUDA"]), fmt_pct(r["FLUJO NETO"])), "") for r in d["filas_dist_mp"]],
        )

    def _plot_resumen_mp(self, d: dict) -> None:
        ax = self.fig.add_subplot(111)
        self._estilizar_ax(ax)
        act = [r for r in d["filas_resumen_mp"] if any(abs(r[t]) > 0.001 for t in TIPOS_MOVIMIENTO)]
        if act:
            mps = [_limpiar_label_plot(r["medio_pago"]) for r in act]
            y = list(range(len(mps)))
            ax.barh([i + 0.25 for i in y], [r["INGRESOS"] for r in act], height=0.25, label=self.tr("kpi_ent"), color=OK)
            ax.barh(y, [sum(r[t] for t in TIPOS_MOVIMIENTO if t != "INGRESOS") for r in act], height=0.25, label=self.tr("kpi_sal"), color=DANGER)
            ax.barh([i - 0.25 for i in y], [r["FLUJO NETO"] for r in act], height=0.25, label=self.tr("kpi_fn"), color=PURPLE)
            ax.set_yticks(y); ax.set_yticklabels(mps, fontsize=8)
            self._fmt_eje(ax, horiz=True)
            ax.legend(facecolor=CARD, edgecolor=BORDER, labelcolor=TEXT, fontsize=8)
        else:
            ax.text(0.5, 0.5, self.tr("no_data"), ha="center", va="center", color=MUTED)
        ax.set_title(self.tr("chart_mp"))

        filas = [((r["medio_pago"], fmt_moneda(r["INGRESOS"]), fmt_moneda(r["COSTO DE VIDA"]), fmt_moneda(r["COSTOS NO ESENCIALES"]), fmt_moneda(r["AHORRO"]), fmt_moneda(r["DEUDA"]), fmt_moneda(r["FLUJO NETO"])), "") for r in d["filas_resumen_mp"]]
        t = d["totales_tipo"]
        filas.append(((self.tr("gran_total"), fmt_moneda(t["INGRESOS"]), fmt_moneda(t["COSTO DE VIDA"]), fmt_moneda(t["COSTOS NO ESENCIALES"]), fmt_moneda(t["AHORRO"]), fmt_moneda(t["DEUDA"]), fmt_moneda(d["flujo_neto"])), "total"))
        self._config_tabla([("mp", self.tr("col_mp"), 120, "w")] + [(k, self.tr_tipo(k), 105, "e") for k in TIPOS_MOVIMIENTO + ["FLUJO NETO"]], filas)

    def _plot_categoria(self, d: dict, tipo: str) -> None:
        cats, medios, mat = d["categorias_por_tipo"][tipo], d["medios"], d["desglose_tipo"][tipo]
        tot_cat = {c: sum(mat[mp][c] for mp in medios) for c in cats}
        tot_mp = {mp: sum(mat[mp][c] for c in cats) for mp in medios}
        ax1, ax2 = self.fig.add_subplot(121), self.fig.add_subplot(122)
        self._estilizar_ax(ax1); self._estilizar_ax(ax2)

        pares = sorted([(c, v) for c, v in tot_cat.items() if abs(v) > 0.001], key=lambda x: x[1])
        if pares:
            ax1.barh([_limpiar_label_plot(c)[:24] for c, _ in pares], [v for _, v in pares], color=COLOR_TIPO.get(tipo, ACCENT), height=0.6)
            self._fmt_eje(ax1, horiz=True)
        else:
            ax1.text(0.5, 0.5, self.tr("no_data"), ha="center", va="center", color=MUTED)
        ax1.set_title(self.tr("chart_cat", t=self.tr_tipo(tipo)))

        pares_mp = [(mp, v) for mp, v in tot_mp.items() if v > 0]
        if pares_mp:
            ax2.pie([v for _, v in pares_mp], labels=[_limpiar_label_plot(m) for m, _ in pares_mp], autopct="%1.1f%%", startangle=90, wedgeprops={"width": 0.45, "edgecolor": CARD}, textprops={"color": TEXT, "fontsize": 8})
        else:
            ax2.text(0.5, 0.5, self.tr("no_data"), ha="center", va="center", color=MUTED)
            ax2.set_xticks([]); ax2.set_yticks([])
        ax2.set_title(self.tr("chart_cat_mp", t=self.tr_tipo(tipo)))

        cats_ord = sorted(cats, key=lambda c: (tot_cat[c] == 0, -tot_cat[c]))
        cols = [("mp", self.tr("col_mp"), 110, "w")] + [(f"c{i}", c, 120, "e") for i, c in enumerate(cats_ord)] + [("tot", "TOTAL", 110, "e")]
        filas = [((mp, *[fmt_moneda(mat[mp][c]) for c in cats_ord], fmt_moneda(tot_mp[mp])), "") for mp in medios]
        filas.append(((self.tr("gran_total"), *[fmt_moneda(tot_cat[c]) for c in cats_ord], fmt_moneda(sum(tot_cat.values()))), "total"))
        self._config_tabla(cols, filas)

    def _plot_anualizado(self) -> None:
        dm = self.anio_datos["meses"]
        ax1, ax2 = self.fig.add_subplot(121), self.fig.add_subplot(122)
        self._estilizar_ax(ax1); self._estilizar_ax(ax2)
        x = list(range(12))
        cortos = [self.tr_mes(m)[:3] for m in MESES]
        ax1.bar([i - 0.18 for i in x], [dm[m]["entradas"] for m in MESES], width=0.36, label=self.tr("kpi_ent"), color=OK)
        ax1.bar([i + 0.18 for i in x], [dm[m]["salidas"] for m in MESES], width=0.36, label=self.tr("kpi_sal"), color=DANGER)
        ax1.set_xticks(x); ax1.set_xticklabels(cortos, fontsize=8); self._fmt_eje(ax1)
        ax1.set_title(self.tr("chart_yr_bars"))
        ax1.legend(facecolor=CARD, edgecolor=BORDER, labelcolor=TEXT, fontsize=8)

        saldos = [dm[m]["saldo_final"] for m in MESES]
        ax2.plot(x, saldos, marker="o", color=CYAN, lw=2)
        ax2.fill_between(x, saldos, color=CYAN, alpha=0.14)
        ax2.set_xticks(x); ax2.set_xticklabels(cortos, fontsize=8); self._fmt_eje(ax2)
        ax2.set_title(self.tr("chart_yr_line"))

        filas = [((self.tr_mes(m), fmt_moneda(dm[m]["saldo_inicial"]), fmt_moneda(dm[m]["entradas"]), fmt_moneda(dm[m]["salidas"]), fmt_moneda(dm[m]["flujo_neto"]), fmt_moneda(dm[m]["saldo_final"])), "") for m in MESES]
        an = self.anio_datos["anual"]
        filas.append(((self.tr("total_yr"), fmt_moneda(an["saldo_inicial"]), fmt_moneda(an["entradas"]), fmt_moneda(an["salidas"]), fmt_moneda(an["flujo_neto"]), fmt_moneda(an["saldo_final"])), "total"))
        self._config_tabla([("m", self.tr("col_month"), 110, "w"), ("si", self.tr("col_ini"), 115, "e"), ("e", self.tr("kpi_ent"), 115, "e"), ("s", self.tr("kpi_sal"), 115, "e"), ("fn", self.tr("kpi_fn"), 115, "e"), ("sf", self.tr("col_fin"), 115, "e")], filas)

    # ------------------------------------------------------------ Agente IA handlers
    def _detectar_ia_async(self) -> None:
        def _worker():
            modelos, oc, ol = self.cliente_ia.listar_modelos()
            self._cola.put(("ia_models", (modelos, oc, ol)))
        threading.Thread(target=_worker, daemon=True).start()

    def _reconstruir_chat_widget(self) -> None:
        self.txt_chat.config(state=tk.NORMAL)
        self.txt_chat.delete("1.0", tk.END)
        for rol, texto in self.chat_historial:
            pref = "Tú: " if rol == "user" else ("🤖 IA: " if rol == "agent" else "ℹ ")
            self.txt_chat.insert(tk.END, pref, rol)
            self.txt_chat.insert(tk.END, texto.strip() + "\n\n")
        self.txt_chat.see(tk.END)
        self.txt_chat.config(state=tk.DISABLED)

    def _agregar_chat(self, rol: str, texto: str) -> None:
        self.chat_historial.append((rol, texto))
        self.txt_chat.config(state=tk.NORMAL)
        pref = "Tú: " if rol == "user" else ("🤖 IA: " if rol == "agent" else "ℹ ")
        self.txt_chat.insert(tk.END, pref, rol)
        self.txt_chat.insert(tk.END, texto.strip() + "\n\n")
        self.txt_chat.see(tk.END)
        self.txt_chat.config(state=tk.DISABLED)

    def _set_ia_busy(self, busy: bool) -> None:
        st = tk.DISABLED if busy else tk.NORMAL
        self.btn_voz_grabar.config(state=st)
        self.btn_voz_audio.config(state=st)
        self.btn_chat_enviar.config(state=st)

    def _refrescar_tabla_ia(self) -> None:
        self.tree_ia.delete(*self.tree_ia.get_children())
        for idx, mv in enumerate(self.movs_pendientes_ia):
            self.tree_ia.insert("", "end", iid=str(idx), values=(
                mv["fecha"], self.tr_tipo(mv["tipo"]), mv["concepto"], mv["medio_pago"], fmt_moneda(mv["importe"]), mv["descripcion"]
            ))

    def _toggle_grabacion_agente(self) -> None:
        if not self.grabador.grabando:
            try:
                self.grabador.iniciar()
                self.btn_voz_grabar.config(text=self.tr("stop_voice"), bg=WARN, fg="#111827")
                self.estado_var.set("🎙 ...")
            except Exception as exc:
                messagebox.showerror("Mic", str(exc))
            return

        self.btn_voz_grabar.config(text=self.tr("rec_voice"), bg=OK, fg="#052E16")
        ruta_wav = os.path.join(tempfile.gettempdir(), "fgps_maestro_voz.wav")
        guardado = self.grabador.detener_y_guardar(ruta_wav)
        if guardado:
            self._procesar_audio_agente([guardado])

    def _subir_audio_agente(self) -> None:
        rutas = filedialog.askopenfilenames(filetypes=FORMATOS_AUDIO)
        if rutas:
            self._procesar_audio_agente(list(rutas))

    def _procesar_audio_agente(self, rutas: List[str]) -> None:
        self._set_ia_busy(True)
        mw = self.var_voz_whisper.get()
        ia_cod = IDIOMAS_AUDIO.get(self.var_voz_idioma.get())
        mia = self.var_voz_ia.get()
        ir = self.var_voz_resp.get()

        def _worker():
            try:
                cats = self.repo.obtener_categorias()
                mps = self.repo.obtener_medios_pago()
                texto, res, aviso = self.agente.procesar_audio(
                    rutas, cats, mps, modelo_whisper=mw, idioma_audio=ia_cod, modelo_ia=mia, idioma_respuesta=ir
                )
                self._cola.put(("agente_ok", (texto, res, aviso)))
            except Exception as exc:
                self._cola.put(("agente_err", str(exc)))
        threading.Thread(target=_worker, daemon=True).start()

    def _enviar_texto_agente(self) -> None:
        texto = self.var_chat_input.get().strip()
        if not texto:
            return
        self.var_chat_input.set("")
        self._set_ia_busy(True)
        mia = self.var_voz_ia.get()
        ir = self.var_voz_resp.get()
        iw = IDIOMAS_AUDIO.get(self.var_voz_idioma.get()) or ""

        def _worker():
            try:
                cats = self.repo.obtener_categorias()
                mps = self.repo.obtener_medios_pago()
                res, aviso = self.agente.interpretar_mensaje(texto, cats, mps, modelo_ia=mia, idioma_respuesta=ir, idioma_whisper=iw)
                self._cola.put(("agente_ok", (texto, res, aviso)))
            except Exception as exc:
                self._cola.put(("agente_err", str(exc)))
        threading.Thread(target=_worker, daemon=True).start()

    def _al_recibir_agente(self, texto_usr: str, res: dict, aviso: str) -> None:
        self._set_ia_busy(False)
        self._agregar_chat("user", texto_usr)
        resp = res.get("respuesta_agente", "")
        if res.get("intencion") == "consulta":
            per = res.get("consulta_periodo") or self.mes_var.get()
            tf = res.get("consulta_tipo")
            datos_txt = self.motor.responder_consulta(int(self.anio_var.get()), per, tf)
            resp = f"{resp}\n\n{datos_txt}" if resp else datos_txt
        self._agregar_chat("agent", resp)

        if res.get("requiere_aclaracion") and res.get("ambiguedades"):
            self._agregar_chat("sys", " | ".join(res["ambiguedades"]))
        if aviso:
            self._agregar_chat("sys", aviso)

        movs = res.get("movimientos") or []
        if movs:
            self.movs_pendientes_ia.extend(movs)
            self._refrescar_tabla_ia()
            if self.var_voz_auto.get():
                self._confirmar_pendientes_ia()

    def _quitar_pendiente_ia(self) -> None:
        for idx in sorted((int(s) for s in self.tree_ia.selection()), reverse=True):
            if 0 <= idx < len(self.movs_pendientes_ia):
                self.movs_pendientes_ia.pop(idx)
        self._refrescar_tabla_ia()

    def _confirmar_pendientes_ia(self) -> None:
        if not self.movs_pendientes_ia:
            return
        ids = []
        for mv in self.movs_pendientes_ia:
            ids.append(self.motor.registrar_operacion(mv["fecha"], mv["tipo"], mv["concepto"], mv["medio_pago"], mv["importe"], mv["descripcion"]))
        total = sum(float(m["importe"]) for m in self.movs_pendientes_ia)
        self.movs_pendientes_ia.clear()
        self._refrescar_tabla_ia()
        self._cargar_y_refrescar()
        msg = f"OK ({', '.join('#' + str(i) for i in ids)} · {fmt_moneda(total)})"
        self._agregar_chat("sys", msg)
        self.estado_var.set(msg)

    # ------------------------------------------------------- CRUD manual y catálogos
    def _obtener_fecha_form_iso(self) -> str:
        if self.cal_fecha is not None:
            return self.cal_fecha.get_date().isoformat()
        txt = self.fecha_txt_var.get().strip()
        for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
            try:
                return dt.datetime.strptime(txt, fmt).date().isoformat()
            except ValueError:
                continue
        raise ValueError("Invalid date (DD/MM/YYYY).")

    def _guardar_movimiento_manual(self) -> None:
        try:
            fecha_iso = self._obtener_fecha_form_iso()
            imp = parsear_importe(self.imp_var.get())
            tipo, cat, mp, desc = self.tipo_var.get(), self.cat_var.get(), self.mp_var.get(), self.desc_var.get()
            if self.editando_id is not None:
                f_obj = dt.datetime.strptime(fecha_iso, "%Y-%m-%d").date()
                self.repo.actualizar_movimiento(self.editando_id, f_obj.year, MESES[f_obj.month - 1], fecha_iso, tipo, cat, desc, imp, mp)
                self._limpiar_form()
            else:
                self.motor.registrar_operacion(fecha_iso, tipo, cat, mp, imp, desc)
                self.imp_var.set(""); self.desc_var.set("")
            f_obj = dt.datetime.strptime(fecha_iso, "%Y-%m-%d").date()
            self.anio_var.set(f_obj.year)
            if self.mes_var.get() != "ANUALIZADO":
                self.mes_var.set(MESES[f_obj.month - 1])
            self._cargar_y_refrescar()
        except Exception as exc:
            messagebox.showwarning("GPS", str(exc))

    def _limpiar_form(self) -> None:
        self.editando_id = None
        self.imp_var.set(""); self.desc_var.set("")
        self.lbl_form_tit.config(text=self.tr("form_new"), fg="#FFFFFF")
        self.btn_guardar.config(text=self.tr("btn_save"), bg=OK, fg="#052E16")
        self.btn_cancelar_ed.pack_forget()

    def _refrescar_historial(self) -> None:
        self.tree_hist.delete(*self.tree_hist.get_children())
        self.fila_ids_hist.clear()
        movs = self.repo.listar_movimientos(int(self.anio_var.get()), self.mes_var.get())
        q = self.filtro_txt_var.get().strip().lower()
        ft = self.filtro_tipo_var.get()
        tot, cnt = 0.0, 0
        for mv in movs:
            if ft != "TODOS" and mv["tipo"] != ft:
                continue
            if q and q not in f"{mv['concepto']} {mv['descripcion']} {mv['medio_pago']} {mv['tipo']}".lower():
                continue
            iid = self.tree_hist.insert("", "end", values=(
                _iso_a_ddmmyyyy(mv["fecha"]), self.tr_mes(mv["mes"]), self.tr_tipo(mv["tipo"]), mv["concepto"],
                mv["descripcion"], mv["medio_pago"], fmt_moneda(mv["importe"])
            ))
            self.fila_ids_hist[iid] = mv["id"]
            tot += float(mv["importe"]); cnt += 1
        self.lbl_hist_sum.config(text=self.tr("hist_sum", n=cnt, s=fmt_moneda(tot)))

    def _editar_sel_hist(self) -> None:
        sel = self.tree_hist.selection()
        if not sel:
            return
        mid = self.fila_ids_hist.get(sel[0])
        mv = next((m for m in self.repo.listar_movimientos(int(self.anio_var.get()), None) if m["id"] == mid), None)
        if not mv:
            return
        self.editando_id = mid
        if self.cal_fecha is not None:
            self.cal_fecha.set_date(dt.datetime.strptime(mv["fecha"][:10], "%Y-%m-%d").date())
        else:
            self.fecha_txt_var.set(_iso_a_ddmmyyyy(mv["fecha"]))
        self.tipo_var.set(mv["tipo"]); self.tipo_display_var.set(self.tr_tipo(mv["tipo"]))
        self._actualizar_cats_form()
        self.cat_var.set(mv["concepto"]); self.mp_var.set(mv["medio_pago"])
        self.imp_var.set(f"{float(mv['importe']):g}"); self.desc_var.set(mv["descripcion"])
        self.lbl_form_tit.config(text=self.tr("form_edit", id=mid), fg=WARN)
        self.btn_guardar.config(text=self.tr("btn_update"), bg=ACCENT, fg="#FFFFFF")
        self.btn_cancelar_ed.pack(fill="x", pady=(6, 0))
        self.mostrar_modulo("registro")

    def _eliminar_sel_hist(self) -> None:
        sel = self.tree_hist.selection()
        if not sel:
            return
        ids = [self.fila_ids_hist[s] for s in sel if s in self.fila_ids_hist]
        for i in ids:
            self.repo.eliminar_movimiento(i)
        self._cargar_y_refrescar()

    def _refrescar_config_tab(self) -> None:
        self.list_cats.delete(0, "end")
        for c in self.repo.obtener_categorias(self.cfg_tipo_var.get()):
            self.list_cats.insert("end", c)
        self.list_mps.delete(0, "end")
        for mp in self.repo.obtener_medios_pago():
            self.list_mps.insert("end", mp)
        self.tree_saldos.delete(*self.tree_saldos.get_children())
        ms = self.anio_datos.get("meses", {})
        for m in MESES:
            d = ms.get(m, {})
            self.tree_saldos.insert("", "end", iid=m, values=(self.tr_mes(m), d.get("modo_saldo", "AUTO"), fmt_moneda(d.get("saldo_inicial", 0)), fmt_moneda(d.get("saldo_final", 0))))

    def _add_cat(self) -> None:
        try:
            self.repo.agregar_categoria(self.cfg_tipo_var.get(), self.new_cat_var.get())
            self.new_cat_var.set(""); self._cargar_y_refrescar()
        except ValueError as e:
            messagebox.showwarning("GPS", str(e))

    def _del_cat(self) -> None:
        sel = self.list_cats.curselection()
        if sel:
            self.repo.eliminar_categoria(self.cfg_tipo_var.get(), self.list_cats.get(sel[0]))
            self._cargar_y_refrescar()

    def _add_mp(self) -> None:
        try:
            self.repo.agregar_medio_pago(self.new_mp_var.get())
            self.new_mp_var.set(""); self._cargar_y_refrescar()
        except ValueError as e:
            messagebox.showwarning("GPS", str(e))

    def _del_mp(self) -> None:
        sel = self.list_mps.curselection()
        if sel:
            self.repo.eliminar_medio_pago(self.list_mps.get(sel[0]))
            self._cargar_y_refrescar()

    def _editar_saldo_dialog(self) -> None:
        sel = self.tree_saldos.selection()
        if not sel:
            return
        mes, anio = sel[0], int(self.anio_var.get())
        modo_a, val_a = self.anio_datos["cfg_saldos"].get(mes, ("AUTO", 0.0))
        win = tk.Toplevel(self.root); win.title(f"{self.tr_mes(mes)} {anio}"); win.geometry("320x190"); win.configure(bg=CARD); win.transient(self.root); win.grab_set()
        mv, vv = tk.StringVar(value=modo_a), tk.StringVar(value=f"{val_a:g}")
        tk.Radiobutton(win, text="AUTO", variable=mv, value="AUTO", bg=CARD, fg=TEXT, selectcolor=INPUT_BG).pack(anchor="w", padx=16, pady=(14, 2))
        tk.Radiobutton(win, text="MANUAL", variable=mv, value="MANUAL", bg=CARD, fg=TEXT, selectcolor=INPUT_BG).pack(anchor="w", padx=16, pady=2)
        tk.Entry(win, textvariable=vv, bg=INPUT_BG, fg=TEXT, insertbackground=TEXT, relief="flat").pack(fill="x", padx=16, pady=10, ipady=4)
        def _ok():
            self.repo.guardar_config_saldo(anio, mes, mv.get(), float(vv.get() or 0) if mv.get() == "MANUAL" else 0.0)
            win.destroy(); self._cargar_y_refrescar()
        self._btn(win, self.tr("btn_save"), _ok, bg=OK, fg="#052E16").pack(pady=6)

    def _exportar_excel(self) -> None:
        anio = int(self.anio_var.get())
        ruta = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")], initialfile=f"Financial_GPS_{anio}.xlsx")
        if ruta:
            self.repo.exportar_excel(ruta, anio, self.anio_datos)
            self.estado_var.set(f"Excel: {ruta}")

    def _procesar_cola(self) -> None:
        try:
            while True:
                ev, payload = self._cola.get_nowait()
                if ev == "ia_models":
                    modelos, oc, ol = payload
                    self.combo_voz_ia.configure(values=modelos)
                    if modelos and self.var_voz_ia.get() not in modelos:
                        self.var_voz_ia.set(modelos[0])
                    act = [n for n, flag in [("OpenCode", oc), ("Ollama", ol)] if flag]
                    self.lbl_ia_badge.config(text=f"● IA: {' + '.join(act)}" if act else "● IA: local", fg=OK if act else WARN)
                elif ev == "agente_ok":
                    self._al_recibir_agente(*payload)
                elif ev == "agente_err":
                    self._set_ia_busy(False)
                    self._agregar_chat("sys", f"Error: {payload}")
        except queue.Empty:
            pass
        try:
            if self.root.winfo_exists():
                self.root.after(150, self._procesar_cola)
        except tk.TclError:
            pass


def main() -> None:
    root = tk.Tk()
    MenuMaestroGPSApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
