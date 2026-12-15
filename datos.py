# -*- coding: utf-8 -*-
"""Capa de persistencia, consultas estructuradas y exportación (`datos.py`).

Sin dependencias de interfaz gráfica (Tkinter) ni de agentes de IA.
"""

from __future__ import annotations

from contextlib import contextmanager
import datetime as dt
import os
import sqlite3
from typing import Dict, List, Optional, Tuple


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "financial_gps.db")

MESES = [
    "ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO",
    "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE",
]

TIPOS_MOVIMIENTO = [
    "INGRESOS",
    "COSTO DE VIDA",
    "COSTOS NO ESENCIALES",
    "AHORRO",
    "DEUDA",
]

PORC_SUGERIDO_DEFAULT = {
    "INGRESOS": 1.00,
    "COSTO DE VIDA": 0.50,
    "COSTOS NO ESENCIALES": 0.30,
    "AHORRO": 0.05,
    "DEUDA": 0.15,
    "FLUJO NETO": 0.00,
}

DEFAULT_CATEGORIAS = {
    "INGRESOS": [
        "💼 Sueldo y prestaciones",
        "🧑‍💻 Trabajo independiente",
        "🏪 Negocio propio",
        "🏠 Arriendos",
        "📈 Ingresos financieros",
        "🛒 Venta de cosas usadas",
        "↩️ Reembolsos",
        "🎁 Regalos o ayudas",
        "📱 Plataformas digitales",
        "⚡ Eventuales o atípicos",
    ],
    "COSTO DE VIDA": [
        "🏠 Vivienda",
        "🍔 Alimentación",
        "🚗 Transporte",
        "🏥 Salud",
        "📚 Educación",
        "🎬 Entretenimiento",
        "💻 Tecnología y comunicaciones",
        "👕 Vestuario",
        "👶 Hijos",
        "🧾 Seguros (vida, salud, hogar, vehículo)",
    ],
    "COSTOS NO ESENCIALES": [
        "🍔 Comidas fuera y delivery",
        "🎬 Entretenimiento y streaming",
        "🛍️ Ropa, tecnología y accesorios por capricho",
        "📆 Suscripciones activas que no usas",
        "💅 Belleza, spa y cuidado estético",
        "✈️ Viajes, vacaciones y escapadas",
        "☕ Cafés, bebidas y snacks para llevar",
        "📱 Apps de pago y servicios digitales no esenciales",
        "⚠️ Multas, recargos e intereses por pagar tarde",
        "🥃 Alcohol, fiesta y vida nocturna",
    ],
    "AHORRO": [
        "🚨 Fondo de emergencia",
        "✈️ Viajes",
        "🏠 Compra de vivienda",
        "🚗 Compra de vehículo",
        "📚 Estudios",
        "📈 Inversiones",
        "👴 Jubilación",
        "💻 Tecnología",
        "🏥 Salud",
        "🎯 Libre destinación (sin destino fijo)",
    ],
    "DEUDA": [
        "💳 Tarjeta de crédito",
        "📄 Préstamo personal",
        "🚗 Crédito de vehículo",
        "🏠 Crédito hipotecario",
        "🎓 Crédito de estudio",
        "👨‍👩‍👧 Préstamo familiar",
        "🤝 Deuda con amigos",
        "🏦 Crédito de libre inversión",
        "⚠️ Sobregiro bancario",
        "📱 Compras a plazos (electrodomésticos, tecnología, etc.)",
    ],
}

DEFAULT_MEDIOS_PAGO = [
    "Nequi",
    "Bancolombia",
    "Daviplata",
    "Mercado pago",
    "Paypal",
    "Binance",
    "Efectivo",
    "BBVA",
    "Rappi Pay",
    "AV. VILLAS",
]


class RepositorioFinanciero:
    """Gestiona la base de datos SQLite, catálogos, presupuestos y exportación."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        self._inicializar_esquema()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _inicializar_esquema(self) -> None:
        with self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS movimientos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    anio INTEGER NOT NULL,
                    mes TEXT NOT NULL,
                    fecha TEXT NOT NULL,
                    tipo TEXT NOT NULL,
                    concepto TEXT NOT NULL,
                    descripcion TEXT NOT NULL DEFAULT '',
                    importe REAL NOT NULL,
                    medio_pago TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_mov_anio_mes
                    ON movimientos(anio, mes);

                CREATE TABLE IF NOT EXISTS categorias (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tipo TEXT NOT NULL,
                    nombre TEXT NOT NULL,
                    orden INTEGER NOT NULL DEFAULT 0,
                    UNIQUE(tipo, nombre)
                );

                CREATE TABLE IF NOT EXISTS medios_pago (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL UNIQUE,
                    orden INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS config_saldos (
                    anio INTEGER NOT NULL,
                    mes TEXT NOT NULL,
                    modo TEXT NOT NULL DEFAULT 'AUTO',
                    saldo_manual REAL NOT NULL DEFAULT 0.0,
                    PRIMARY KEY (anio, mes)
                );

                CREATE TABLE IF NOT EXISTS presupuestos (
                    tipo TEXT PRIMARY KEY,
                    porcentaje_sugerido REAL NOT NULL
                );
                """
            )

            if conn.execute("SELECT COUNT(*) FROM categorias").fetchone()[0] == 0:
                for tipo, items in DEFAULT_CATEGORIAS.items():
                    for idx, nombre in enumerate(items):
                        conn.execute(
                            "INSERT OR IGNORE INTO categorias(tipo, nombre, orden) VALUES(?,?,?)",
                            (tipo, nombre, idx),
                        )

            if conn.execute("SELECT COUNT(*) FROM medios_pago").fetchone()[0] == 0:
                for idx, mp in enumerate(DEFAULT_MEDIOS_PAGO):
                    conn.execute(
                        "INSERT OR IGNORE INTO medios_pago(nombre, orden) VALUES(?,?)",
                        (mp, idx),
                    )

            if conn.execute("SELECT COUNT(*) FROM presupuestos").fetchone()[0] == 0:
                for tipo, pct in PORC_SUGERIDO_DEFAULT.items():
                    conn.execute(
                        "INSERT OR IGNORE INTO presupuestos(tipo, porcentaje_sugerido) VALUES(?,?)",
                        (tipo, float(pct)),
                    )

    # ------------------------------------------------------------------ Catálogos
    def obtener_anios(self) -> List[int]:
        anio_actual = dt.date.today().year
        anios = {anio_actual}
        with self._conn() as conn:
            for r in conn.execute("SELECT DISTINCT anio FROM movimientos"):
                anios.add(int(r["anio"]))
            for r in conn.execute("SELECT DISTINCT anio FROM config_saldos"):
                anios.add(int(r["anio"]))
        return sorted(anios)

    def obtener_categorias(self, tipo: Optional[str] = None) -> Dict[str, List[str]] | List[str]:
        with self._conn() as conn:
            if tipo is not None:
                rows = conn.execute(
                    "SELECT nombre FROM categorias WHERE tipo=? ORDER BY orden, id",
                    (tipo,),
                ).fetchall()
                return [r["nombre"] for r in rows]
            res = {t: [] for t in TIPOS_MOVIMIENTO}
            rows = conn.execute("SELECT tipo, nombre FROM categorias ORDER BY orden, id").fetchall()
            for r in rows:
                res.setdefault(r["tipo"], []).append(r["nombre"])
            return res

    def agregar_categoria(self, tipo: str, nombre: str) -> None:
        nombre = nombre.strip()
        if not nombre:
            raise ValueError("El nombre de la categoría no puede estar vacío.")
        with self._conn() as conn:
            max_o = conn.execute(
                "SELECT COALESCE(MAX(orden), -1) FROM categorias WHERE tipo=?", (tipo,)
            ).fetchone()[0]
            conn.execute(
                "INSERT OR IGNORE INTO categorias(tipo, nombre, orden) VALUES(?,?,?)",
                (tipo, nombre, max_o + 1),
            )

    def eliminar_categoria(self, tipo: str, nombre: str) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM categorias WHERE tipo=? AND nombre=?", (tipo, nombre))

    def obtener_medios_pago(self) -> List[str]:
        with self._conn() as conn:
            rows = conn.execute("SELECT nombre FROM medios_pago ORDER BY orden, id").fetchall()
            return [r["nombre"] for r in rows]

    def agregar_medio_pago(self, nombre: str) -> None:
        nombre = nombre.strip()
        if not nombre:
            raise ValueError("El medio de pago no puede estar vacío.")
        with self._conn() as conn:
            max_o = conn.execute("SELECT COALESCE(MAX(orden), -1) FROM medios_pago").fetchone()[0]
            conn.execute(
                "INSERT OR IGNORE INTO medios_pago(nombre, orden) VALUES(?,?)",
                (nombre, max_o + 1),
            )

    def eliminar_medio_pago(self, nombre: str) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM medios_pago WHERE nombre=?", (nombre,))

    # --------------------------------------------------------- Saldos y presupuestos
    def obtener_config_saldos(self, anio: int) -> Dict[str, Tuple[str, float]]:
        res = {m: ("MANUAL" if m == "ENERO" else "AUTO", 0.0) for m in MESES}
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT mes, modo, saldo_manual FROM config_saldos WHERE anio=?",
                (anio,),
            ).fetchall()
            for r in rows:
                res[r["mes"]] = (r["modo"], float(r["saldo_manual"]))
        return res

    def guardar_config_saldo(self, anio: int, mes: str, modo: str, saldo_manual: float = 0.0) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO config_saldos(anio, mes, modo, saldo_manual) VALUES(?,?,?,?) "
                "ON CONFLICT(anio, mes) DO UPDATE SET modo=excluded.modo, saldo_manual=excluded.saldo_manual",
                (anio, mes, modo, float(saldo_manual)),
            )

    def obtener_presupuestos(self) -> Dict[str, float]:
        res = dict(PORC_SUGERIDO_DEFAULT)
        with self._conn() as conn:
            for r in conn.execute("SELECT tipo, porcentaje_sugerido FROM presupuestos"):
                res[r["tipo"]] = float(r["porcentaje_sugerido"])
        return res

    def guardar_presupuesto(self, tipo: str, porcentaje: float) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO presupuestos(tipo, porcentaje_sugerido) VALUES(?,?) "
                "ON CONFLICT(tipo) DO UPDATE SET porcentaje_sugerido=excluded.porcentaje_sugerido",
                (tipo, float(porcentaje)),
            )

    # --------------------------------------------------------------- Movimientos
    def contar_movimientos(self) -> int:
        with self._conn() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM movimientos").fetchone()[0])

    def listar_movimientos(self, anio: int, mes: Optional[str] = None) -> List[dict]:
        with self._conn() as conn:
            if mes and mes != "ANUALIZADO":
                rows = conn.execute(
                    "SELECT * FROM movimientos WHERE anio=? AND mes=? ORDER BY fecha DESC, id DESC",
                    (anio, mes),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM movimientos WHERE anio=? ORDER BY fecha DESC, id DESC",
                    (anio,),
                ).fetchall()
            return [dict(r) for r in rows]

    def insertar_movimiento(
        self,
        anio: int,
        mes: str,
        fecha_iso: str,
        tipo: str,
        concepto: str,
        descripcion: str,
        importe: float,
        medio_pago: str,
    ) -> int:
        now = dt.datetime.now().isoformat(timespec="seconds")
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO movimientos(anio, mes, fecha, tipo, concepto, descripcion, importe, medio_pago, created_at)
                VALUES(?,?,?,?,?,?,?,?,?)
                """,
                (anio, mes, fecha_iso, tipo, concepto, descripcion.strip(), float(importe), medio_pago, now),
            )
            return int(cur.lastrowid)

    def actualizar_movimiento(
        self,
        mov_id: int,
        anio: int,
        mes: str,
        fecha_iso: str,
        tipo: str,
        concepto: str,
        descripcion: str,
        importe: float,
        medio_pago: str,
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                UPDATE movimientos
                SET anio=?, mes=?, fecha=?, tipo=?, concepto=?, descripcion=?, importe=?, medio_pago=?
                WHERE id=?
                """,
                (anio, mes, fecha_iso, tipo, concepto, descripcion.strip(), float(importe), medio_pago, mov_id),
            )

    def eliminar_movimiento(self, mov_id: int) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM movimientos WHERE id=?", (mov_id,))

    # ---------------------------------------------------- Consultas y Exportación
    def movimientos_dataframe(self, anio: int, mes: Optional[str] = None):
        """Retorna los movimientos como DataFrame de Pandas."""
        import pandas as pd

        rows = self.listar_movimientos(anio, mes)
        cols = ["id", "anio", "mes", "fecha", "tipo", "concepto", "descripcion", "importe", "medio_pago", "created_at"]
        return pd.DataFrame(rows, columns=cols) if not rows else pd.DataFrame(rows)

    def exportar_excel(self, ruta: str, anio: int, resumen_anual: dict) -> None:
        """Exporta el resumen anualizado y todos los movimientos del año a Excel (.xlsx)."""
        import openpyxl

        wb = openpyxl.Workbook()
        ws_an = wb.active
        ws_an.title = "ANUALIZADO"
        ws_an.append(["MES", "SALDO INICIAL", "ENTRADAS", "SALIDAS", "FLUJO NETO", "SALDO FINAL"])
        for m in MESES:
            dm = resumen_anual["meses"][m]
            ws_an.append([m, dm["saldo_inicial"], dm["entradas"], dm["salidas"], dm["flujo_neto"], dm["saldo_final"]])
        an = resumen_anual["anual"]
        ws_an.append(["TOTAL ANUAL", an["saldo_inicial"], an["entradas"], an["salidas"], an["flujo_neto"], an["saldo_final"]])

        ws_mv = wb.create_sheet("MOVIMIENTOS")
        ws_mv.append(["ID", "AÑO", "MES", "FECHA", "TIPO", "CATEGORÍA", "DESCRIPCIÓN", "IMPORTE", "MEDIO DE PAGO"])
        for mv in self.listar_movimientos(anio, None):
            ws_mv.append([
                mv["id"], mv["anio"], mv["mes"], mv["fecha"], mv["tipo"],
                mv["concepto"], mv["descripcion"], mv["importe"], mv["medio_pago"],
            ])

        wb.save(ruta)
