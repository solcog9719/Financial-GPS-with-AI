# -*- coding: utf-8 -*-
"""Lógica financiera, reglas de negocio, validación e indicadores (`motor.py`).

Sin dependencias de interfaz gráfica (Tkinter) ni de SQL directo.
"""

from __future__ import annotations

import datetime as dt
from typing import Dict, List, Optional, Tuple

from datos import MESES, TIPOS_MOVIMIENTO, RepositorioFinanciero


def fmt_moneda(valor: float, decimales: int = 2) -> str:
    """Formatea un valor numérico en estilo moneda."""
    if abs(valor) < 0.005:
        return "$ -"
    neg = valor < 0
    v = abs(valor)
    txt = f"{v:,.0f}" if (decimales == 0 or abs(v - round(v)) < 0.005) else f"{v:,.{decimales}f}"
    return f"-${txt}" if neg else f"${txt}"


def fmt_pct(valor: float) -> str:
    """Formatea una proporción [0..1] en porcentaje."""
    return f"{valor * 100:.2f}%"


def parsear_importe(texto: str | float | int) -> float:
    """Convierte texto monetario ('150,000', '45k', '1.5 millones') a float."""
    if isinstance(texto, (int, float)):
        val = float(texto)
    else:
        s = str(texto or "").lower().strip().replace("$", "").replace("cop", "").replace("usd", "").replace(" ", "")
        if not s:
            raise ValueError("El importe está vacío.")
        mult = 1.0
        if s.endswith(("millones", "millon", "m")):
            s = s.removesuffix("millones").removesuffix("millon").removesuffix("m")
            mult = 1_000_000.0
        elif s.endswith(("mil", "k")):
            s = s.removesuffix("mil").removesuffix("k")
            mult = 1_000.0

        if "," in s and "." in s:
            s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
        elif "," in s:
            partes = s.split(",")
            s = s.replace(",", "") if len(partes[-1]) == 3 else s.replace(",", ".")
        elif "." in s and mult == 1.0:
            partes = s.split(".")
            if len(partes[-1]) == 3 and len(partes[0]) >= 1:
                s = s.replace(".", "")
        val = float(s) * mult

    if abs(val) < 1e-9:
        raise ValueError("El importe no puede ser cero.")
    return round(val, 2)


def validar_movimiento(
    fecha_iso: str,
    tipo: str,
    concepto: str,
    medio_pago: str,
    importe: float,
    descripcion: str = "",
) -> dict:
    """Valida reglas de negocio de una operación antes de persistir."""
    f_obj = dt.datetime.strptime(str(fecha_iso).strip()[:10], "%Y-%m-%d").date()
    if tipo not in TIPOS_MOVIMIENTO:
        raise ValueError(f"Tipo de movimiento inválido: {tipo}")
    if not str(concepto or "").strip():
        raise ValueError("La categoría / concepto es obligatoria.")
    if not str(medio_pago or "").strip():
        raise ValueError("El medio de pago es obligatorio.")

    imp = float(importe)
    if abs(imp) < 1e-9:
        raise ValueError("El importe no puede ser 0.")
    if tipo != "INGRESOS":
        imp = abs(imp)

    return {
        "anio": f_obj.year,
        "mes": MESES[f_obj.month - 1],
        "fecha": f_obj.isoformat(),
        "tipo": tipo,
        "concepto": concepto.strip(),
        "medio_pago": medio_pago.strip(),
        "importe": round(imp, 2),
        "descripcion": str(descripcion or "").strip()[:150],
    }


class MotorFinanciero:
    """Calcula flujo de caja, presupuestos, alertas y consultas financieras bajo demanda."""

    def __init__(self, repo: RepositorioFinanciero):
        self.repo = repo

    def registrar_operacion(
        self,
        fecha_iso: str,
        tipo: str,
        concepto: str,
        medio_pago: str,
        importe: float,
        descripcion: str = "",
    ) -> int:
        valid = validar_movimiento(fecha_iso, tipo, concepto, medio_pago, importe, descripcion)
        return self.repo.insertar_movimiento(
            valid["anio"],
            valid["mes"],
            valid["fecha"],
            valid["tipo"],
            valid["concepto"],
            valid["descripcion"],
            valid["importe"],
            valid["medio_pago"],
        )

    def calcular_mes(
        self,
        anio: int,
        mes: str,
        movs_mes: Optional[List[dict]] = None,
        saldo_inicial: float = 0.0,
    ) -> dict:
        if movs_mes is None:
            movs_mes = self.repo.listar_movimientos(anio, mes)

        medios = list(self.repo.obtener_medios_pago())
        for mv in movs_mes:
            if mv["medio_pago"] and mv["medio_pago"] not in medios:
                medios.append(mv["medio_pago"])

        categorias_por_tipo = {t: list(self.repo.obtener_categorias(t)) for t in TIPOS_MOVIMIENTO}
        for mv in movs_mes:
            t, c = mv["tipo"], mv["concepto"]
            if t in categorias_por_tipo and c and c not in categorias_por_tipo[t]:
                categorias_por_tipo[t].append(c)

        resumen_mp = {mp: {t: 0.0 for t in TIPOS_MOVIMIENTO} for mp in medios}
        desglose_tipo = {
            t: {mp: {cat: 0.0 for cat in categorias_por_tipo[t]} for mp in medios}
            for t in TIPOS_MOVIMIENTO
        }

        for mv in movs_mes:
            mp, t, cat, imp = mv["medio_pago"], mv["tipo"], mv["concepto"], float(mv["importe"])
            if mp in resumen_mp and t in resumen_mp[mp]:
                resumen_mp[mp][t] += imp
            if t in desglose_tipo and mp in desglose_tipo[t] and cat in desglose_tipo[t][mp]:
                desglose_tipo[t][mp][cat] += imp

        totales_tipo = {t: sum(resumen_mp[mp][t] for mp in medios) for t in TIPOS_MOVIMIENTO}
        entradas = totales_tipo["INGRESOS"]
        salidas = sum(totales_tipo[t] for t in TIPOS_MOVIMIENTO if t != "INGRESOS")
        flujo_neto = entradas - salidas
        saldo_final = saldo_inicial + entradas - salidas

        filas_resumen_mp = []
        for mp in medios:
            ing_mp = resumen_mp[mp]["INGRESOS"]
            sal_mp = sum(resumen_mp[mp][t] for t in TIPOS_MOVIMIENTO if t != "INGRESOS")
            filas_resumen_mp.append({"medio_pago": mp, **resumen_mp[mp], "FLUJO NETO": ing_mp - sal_mp})

        filas_dist_mp = []
        for row in filas_resumen_mp:
            ing_mp = row["INGRESOS"]
            filas_dist_mp.append({
                "medio_pago": row["medio_pago"],
                "INGRESOS": (row["INGRESOS"] / totales_tipo["INGRESOS"]) if totales_tipo["INGRESOS"] else 0.0,
                "COSTO DE VIDA": (row["COSTO DE VIDA"] / totales_tipo["COSTO DE VIDA"]) if totales_tipo["COSTO DE VIDA"] else 0.0,
                "COSTOS NO ESENCIALES": (row["COSTOS NO ESENCIALES"] / totales_tipo["COSTOS NO ESENCIALES"]) if totales_tipo["COSTOS NO ESENCIALES"] else 0.0,
                "AHORRO": (row["AHORRO"] / totales_tipo["AHORRO"]) if totales_tipo["AHORRO"] else 0.0,
                "DEUDA": (row["DEUDA"] / totales_tipo["DEUDA"]) if totales_tipo["DEUDA"] else 0.0,
                "FLUJO NETO": (row["FLUJO NETO"] / ing_mp) if ing_mp else 0.0,
            })

        presupuestos = self.repo.obtener_presupuestos()
        filas_flujo = []
        alertas = []
        for concepto in TIPOS_MOVIMIENTO + ["FLUJO NETO"]:
            imp = flujo_neto if concepto == "FLUJO NETO" else totales_tipo[concepto]
            pct_real = (imp / entradas) if entradas else 0.0
            pct_sug = presupuestos.get(concepto, 0.0)
            desv = pct_real - pct_sug
            filas_flujo.append({
                "concepto": concepto,
                "importe": imp,
                "pct_real": pct_real,
                "pct_sugerido": pct_sug,
                "desviacion": desv,
            })
            if entradas > 0:
                if concepto in ("COSTO DE VIDA", "COSTOS NO ESENCIALES", "DEUDA") and pct_real > pct_sug:
                    alertas.append(f"{concepto}: {pct_real * 100:.1f}% supera el sugerido ({pct_sug * 100:.0f}%).")
                elif concepto == "AHORRO" and pct_real < pct_sug:
                    alertas.append(f"AHORRO: {pct_real * 100:.1f}% por debajo de la meta ({pct_sug * 100:.0f}%).")

        return {
            "mes": mes,
            "anio": anio,
            "saldo_inicial": saldo_inicial,
            "entradas": entradas,
            "salidas": salidas,
            "flujo_neto": flujo_neto,
            "saldo_final": saldo_final,
            "totales_tipo": totales_tipo,
            "medios": medios,
            "categorias_por_tipo": categorias_por_tipo,
            "filas_resumen_mp": filas_resumen_mp,
            "filas_dist_mp": filas_dist_mp,
            "filas_flujo": filas_flujo,
            "alertas": alertas,
            "desglose_tipo": desglose_tipo,
            "num_movimientos": len(movs_mes),
        }

    def calcular_anio_completo(self, anio: int) -> dict:
        movs_todos = self.repo.listar_movimientos(anio, None)
        por_mes = {m: [] for m in MESES}
        for mv in movs_todos:
            if mv["mes"] in por_mes:
                por_mes[mv["mes"]].append(mv)

        cfg_saldos = self.repo.obtener_config_saldos(anio)
        datos_meses: Dict[str, dict] = {}
        saldo_arrastre = 0.0

        for m in MESES:
            modo, saldo_man = cfg_saldos.get(m, ("AUTO", 0.0))
            saldo_ini = float(saldo_man) if modo == "MANUAL" else saldo_arrastre
            calc = self.calcular_mes(anio, m, por_mes[m], saldo_inicial=saldo_ini)
            calc["modo_saldo"] = modo
            datos_meses[m] = calc
            saldo_arrastre = calc["saldo_final"]

        anual_calc = self.calcular_mes(
            anio,
            "ANUALIZADO",
            movs_todos,
            saldo_inicial=datos_meses["ENERO"]["saldo_inicial"],
        )
        anual_calc["saldo_inicial"] = datos_meses["ENERO"]["saldo_inicial"]
        anual_calc["saldo_final"] = datos_meses["DICIEMBRE"]["saldo_final"]
        anual_calc["datos_meses"] = datos_meses
        return {"meses": datos_meses, "anual": anual_calc, "cfg_saldos": cfg_saldos}

    def responder_consulta(self, anio: int, mes: str = "ANUALIZADO", tipo_filtro: Optional[str] = None) -> str:
        """Genera un resumen financiero estructurado para consultas bajo demanda del agente."""
        res = self.calcular_anio_completo(anio)
        d = res["anual"] if mes == "ANUALIZADO" or mes not in res["meses"] else res["meses"][mes]

        lineas = [
            f"Resumen {d['mes']} {anio} ({d['num_movimientos']} movimientos):",
            f"- Saldo inicial: {fmt_moneda(d['saldo_inicial'])}",
            f"- Entradas: {fmt_moneda(d['entradas'])}",
            f"- Salidas: {fmt_moneda(d['salidas'])}",
            f"- Flujo neto: {fmt_moneda(d['flujo_neto'])}",
            f"- Saldo final: {fmt_moneda(d['saldo_final'])}",
        ]

        if tipo_filtro and tipo_filtro in d["desglose_tipo"]:
            mat = d["desglose_tipo"][tipo_filtro]
            cats = d["categorias_por_tipo"][tipo_filtro]
            tot_cats = sorted(
                [(c, sum(mat[mp][c] for mp in d["medios"])) for c in cats],
                key=lambda x: -x[1],
            )
            activas = [(c, v) for c, v in tot_cats if abs(v) > 0.005]
            if activas:
                lineas.append(f"Desglose {tipo_filtro}:")
                lineas.extend(f"  · {c}: {fmt_moneda(v)}" for c, v in activas[:6])

        if d["alertas"]:
            lineas.append("Alertas de desviación presupuestal:")
            lineas.extend(f"  ! {a}" for a in d["alertas"])

        return "\n".join(lineas)
