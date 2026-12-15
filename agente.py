# -*- coding: utf-8 -*-
"""Agente de IA multimodal y procesamiento de voz (`agente.py`).

Responsabilidades:
- Captura de micrófono, conversión de audio y transcripción con Whisper (multi-idioma).
- Extracción estructurada de operaciones financieras y detección de ambigüedades.
- Detección de consultas financieras bajo demanda mediante lenguaje natural.

Sin dependencias de Tkinter ni acceso directo a SQLite.
"""

from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import urllib.request
import wave
from typing import Dict, List, Optional, Tuple

from datos import MESES, TIPOS_MOVIMIENTO
from motor import parsear_importe


SAMPLE_RATE = 16000
MODELOS_WHISPER = ["tiny", "base", "small", "medium"]

IDIOMAS_AUDIO = {
    "Automático": None,
    "Español": "es",
    "Inglés": "en",
    "Portugués": "pt",
    "Francés": "fr",
    "Alemán": "de",
    "Italiano": "it",
    "Japonés": "ja",
    "Chino simplificado": "zh",
}

IDIOMAS_RESPUESTA = [
    "Mismo idioma del usuario",
    "Español",
    "Inglés",
    "Portugués",
    "Francés",
    "Alemán",
    "Italiano",
    "Japonés",
    "Chino simplificado",
]

FORMATOS_AUDIO = [
    ("Todos los audios", "*.ogg *.opus *.mp3 *.wav *.m4a *.flac *.webm *.aac *.wma"),
    ("Notas de voz OGG / OPUS", "*.ogg *.opus"),
    ("MP3 / M4A / AAC", "*.mp3 *.m4a *.aac"),
    ("WAV / FLAC", "*.wav *.flac"),
    ("Todos los archivos", "*.*"),
]

OLLAMA_BASE = "http://localhost:11434"
OLLAMA_URL = f"{OLLAMA_BASE}/api/generate"
OLLAMA_TAGS_URL = f"{OLLAMA_BASE}/api/tags"
OLLAMA_DEFAULT = "ollama/qwen2.5:3b"
OPENCODE_DEFAULT = "opencode/deepseek-v4.1-flash-free"


def norm_txt(texto: str) -> str:
    s = unicodedata.normalize("NFKD", str(texto or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = "".join(ch for ch in s if ord(ch) <= 0x24FF and ch not in ("\ufe0f", "\u200d"))
    return re.sub(r"\s+", " ", s).strip().lower()


# ---------------------------------------------------------------------------
# Audio y Speech-to-Text (Whisper)
# ---------------------------------------------------------------------------
def buscar_ffmpeg() -> Optional[str]:
    ruta = shutil.which("ffmpeg")
    if ruta:
        return ruta
    candidatos = [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        os.path.expandvars(
            r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-*\bin\ffmpeg.exe"
        ),
    ]
    for patron in candidatos:
        for match in glob.glob(patron):
            if os.path.isfile(match):
                return match
    return None


def convertir_a_wav(ruta_entrada: str, ruta_salida_wav: str, sample_rate: int = SAMPLE_RATE) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(ruta_salida_wav)), exist_ok=True)
    ffmpeg_exe = buscar_ffmpeg()
    if ffmpeg_exe:
        cmd = [
            ffmpeg_exe, "-y", "-i", ruta_entrada,
            "-ac", "1", "-ar", str(sample_rate), "-sample_fmt", "s16",
            ruta_salida_wav,
        ]
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        if res.returncode != 0:
            detalle = (res.stderr or "").strip().splitlines()[-3:]
            raise RuntimeError("Error convirtiendo audio con ffmpeg:\n" + "\n".join(detalle))
        return ruta_salida_wav

    if ruta_entrada.lower().endswith(".wav"):
        with wave.open(ruta_entrada, "rb") as src:
            if src.getframerate() == sample_rate and src.getnchannels() == 1 and src.getsampwidth() == 2:
                with wave.open(ruta_salida_wav, "wb") as dst:
                    dst.setparams(src.getparams())
                    dst.writeframes(src.readframes(src.getnframes()))
                return ruta_salida_wav

    raise RuntimeError("Para formatos distintos a WAV 16kHz mono necesitas ffmpeg instalado.")


def consolidar_audios(rutas: List[str], carpeta_temp: str, salida_wav: str, pausa_seg: float = 0.6) -> str:
    if not rutas:
        raise ValueError("No hay archivos de audio para procesar.")
    os.makedirs(carpeta_temp, exist_ok=True)
    wavs = []
    for idx, ruta in enumerate(rutas):
        wav_limpio = os.path.join(carpeta_temp, f"norm_{idx:03d}.wav")
        convertir_a_wav(ruta, wav_limpio)
        wavs.append(wav_limpio)

    with wave.open(wavs[0], "rb") as base:
        params = base.getparams()

    silencio = b"\x00" * int(params.framerate * pausa_seg) * params.nchannels * params.sampwidth
    os.makedirs(os.path.dirname(os.path.abspath(salida_wav)), exist_ok=True)
    with wave.open(salida_wav, "wb") as salida:
        salida.setparams(params)
        for i, wp in enumerate(wavs):
            with wave.open(wp, "rb") as actual:
                salida.writeframes(actual.readframes(actual.getnframes()))
            if i < len(wavs) - 1:
                salida.writeframes(silencio)
    return salida_wav


def transcribir_audio_con_idioma(ruta_wav: str, modelo: str = "base", idioma: Optional[str] = None) -> Tuple[str, str]:
    """Transcribe con Whisper y retorna (texto, codigo_idioma)."""
    carpeta_salida = tempfile.mkdtemp(prefix="fgps_whisper_")
    comando = [
        sys.executable, "-m", "whisper", ruta_wav,
        "--model", modelo,
        "--output_format", "json",
        "--output_dir", carpeta_salida,
        "--fp16", "False",
    ]
    if idioma:
        comando += ["--language", idioma]

    entorno = dict(os.environ)
    entorno["PYTHONIOENCODING"] = "utf-8"
    entorno["PYTHONUTF8"] = "1"
    ffmpeg_exe = buscar_ffmpeg()
    if ffmpeg_exe:
        entorno["PATH"] = os.path.dirname(ffmpeg_exe) + os.pathsep + entorno.get("PATH", "")

    try:
        res = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            env=entorno,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        if res.returncode != 0:
            err = (res.stderr or res.stdout or "Error ejecutando Whisper").strip()
            raise RuntimeError("Fallo Whisper:\n" + "\n".join(err.splitlines()[-6:]))

        base = os.path.splitext(os.path.basename(ruta_wav))[0]
        ruta_json = os.path.join(carpeta_salida, f"{base}.json")
        if not os.path.isfile(ruta_json):
            return "", idioma or "es"
        with open(ruta_json, "r", encoding="utf-8") as f:
            data = json.load(f)
        return (data.get("text") or "").strip(), (data.get("language") or idioma or "es").strip().lower()
    finally:
        shutil.rmtree(carpeta_salida, ignore_errors=True)


class GrabadorVoz:
    """Captura audio mono 16kHz desde el micrófono sin acoplamiento con Tkinter."""

    def __init__(self, sample_rate: int = SAMPLE_RATE):
        self.sample_rate = sample_rate
        self.grabando = False
        self._frames = []
        self._stream = None

    def iniciar(self) -> None:
        import sounddevice as sd

        if self.grabando:
            return
        self._frames = []
        self.grabando = True
        self._stream = sd.InputStream(
            samplerate=self.sample_rate, channels=1, dtype="int16", callback=self._cb
        )
        self._stream.start()

    def _cb(self, indata, _frames, _time_info, _status) -> None:
        if self.grabando:
            self._frames.append(indata.copy())

    def detener_y_guardar(self, ruta_wav: str) -> Optional[str]:
        import numpy as np
        from scipy.io.wavfile import write as write_wav

        self.grabando = False
        try:
            if self._stream:
                self._stream.stop()
                self._stream.close()
                self._stream = None
        except Exception:
            pass

        if not self._frames:
            return None
        audio = np.concatenate(self._frames, axis=0)
        os.makedirs(os.path.dirname(os.path.abspath(ruta_wav)), exist_ok=True)
        write_wav(ruta_wav, self.sample_rate, audio)
        return ruta_wav


# ---------------------------------------------------------------------------
# Cliente LLM (OpenCode CLI + Ollama local)
# ---------------------------------------------------------------------------
class ClienteIA:
    """Abstrae llamadas a modelos OpenCode y Ollama con fallback automático."""

    def __init__(self):
        self.opencode_agotado = False

    @staticmethod
    def buscar_opencode() -> Optional[str]:
        ruta = shutil.which("opencode")
        if ruta:
            return ruta
        candidatos = [
            os.path.expandvars(
                r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Anomaly.OpenCode_Microsoft.Winget.Source_8wekyb3d8bbwe\opencode.exe"
            ),
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\opencode\opencode.exe"),
        ]
        for patron in candidatos:
            for match in glob.glob(patron):
                if os.path.isfile(match):
                    return match
        return None

    def listar_modelos(self) -> Tuple[List[str], bool, bool]:
        oc, ol = [], []
        exe = self.buscar_opencode()
        if exe:
            try:
                res = subprocess.run(
                    [exe, "models"],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    timeout=12,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                )
                if res.returncode == 0:
                    oc = [ln.strip() for ln in res.stdout.splitlines() if ln.strip().startswith("opencode/")]
            except Exception:
                pass
        try:
            req = urllib.request.Request(OLLAMA_TAGS_URL, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=3) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            ol = [f"ollama/{m['name']}" for m in (data.get("models") or []) if m.get("name")]
        except Exception:
            pass

        combinados = []
        if OPENCODE_DEFAULT in oc:
            combinados.append(OPENCODE_DEFAULT)
        for m in oc + ol:
            if m not in combinados:
                combinados.append(m)
        if not combinados:
            combinados = [OPENCODE_DEFAULT, OLLAMA_DEFAULT]
        return combinados, bool(oc), bool(ol)

    def _opencode_generar(self, prompt: str, modelo: str, timeout: int = 90) -> str:
        exe = self.buscar_opencode()
        if not exe:
            raise RuntimeError("OpenCode CLI no encontrado.")
        res = subprocess.run(
            [exe, "run", "--standalone", "--archived", "-m", modelo, "--format", "json", prompt],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        partes = []
        err_msg = None
        for ln in (res.stdout or "").splitlines():
            ln = ln.strip()
            if not ln.startswith("{"):
                continue
            try:
                ev = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if ev.get("type") == "text":
                txt = (ev.get("part") or {}).get("text")
                if txt:
                    partes.append(str(txt))
            elif ev.get("type") == "error":
                e = ev.get("error") or {}
                err_msg = e.get("message") or e.get("type") or str(e)
        if err_msg:
            raise RuntimeError(err_msg)
        out = "".join(partes).strip()
        if out:
            return out
        raise RuntimeError((res.stderr or res.stdout or "OpenCode sin respuesta").strip())

    def _ollama_generar(self, prompt: str, modelo: str = OLLAMA_DEFAULT, timeout: int = 180) -> str:
        nombre = modelo.split("ollama/", 1)[1] if modelo.startswith("ollama/") else (modelo or "qwen2.5:3b")
        carga = json.dumps({
            "model": nombre,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.15, "num_ctx": 8192},
        }).encode("utf-8")
        req = urllib.request.Request(OLLAMA_URL, data=carga, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return (data.get("response") or "").strip()

    def generar(self, prompt: str, modelo: str = OPENCODE_DEFAULT, timeout: int = 120) -> Tuple[str, str]:
        if modelo.startswith("opencode/"):
            if self.opencode_agotado:
                _, _, has_ol = self.listar_modelos()
                if has_ol:
                    return self._ollama_generar(prompt, OLLAMA_DEFAULT, timeout), f"OpenCode sin cuota; usando {OLLAMA_DEFAULT}."
            try:
                return self._opencode_generar(prompt, modelo, timeout=min(timeout, 90)), ""
            except Exception as exc:
                if any(k in str(exc).lower() for k in ("limit reached", "quota", "429")):
                    self.opencode_agotado = True
                models, _, has_ol = self.listar_modelos()
                ol_pick = next((m for m in models if m.startswith("ollama/")), OLLAMA_DEFAULT)
                if has_ol:
                    return self._ollama_generar(prompt, ol_pick, timeout), f"Fallback a {ol_pick} ({exc})."
                raise
        return self._ollama_generar(prompt, modelo, timeout), ""


# ---------------------------------------------------------------------------
# NLU Financiero Multimodal (Registro + Consultas + Ambigüedades)
# ---------------------------------------------------------------------------
PLANTILLA_NLU_FINANCIERO = """You are the intelligent multimodal financial agent for "Financial GPS with AI".
Analyze USER_TEXT (spoken note or keyboard input in ANY language) and decide whether the user wants:
- "registro": add 1 or more financial operations (income, expense, saving, debt).
- "consulta": ask for a financial summary, period balance, category breakdown, or budget deviation alerts.
- "aclaracion": missing critical info (e.g. unclear amount or contradictory operation).

TODAY: {hoy} ({dia_semana}) | YESTERDAY: {ayer}
REPLY_LANGUAGE: {idioma_respuesta}

VALID_TYPES_AND_CATEGORIES:
{catalogos_json}

VALID_PAYMENT_METHODS:
{medios_json}

RULES:
1. For "registro": extract EVERY transaction into "movimientos" with POSITIVE "importe" (e.g. 45000 for "45k"/"45 mil"), YYYY-MM-DD "fecha", exact VALID_TYPE, exact VALID_CATEGORY (including emoji), exact VALID_PAYMENT_METHOD ("Efectivo" if not specified), and concise "descripcion".
2. If an amount or operation is ambiguous or incomplete, list brief questions in "ambiguedades" and set "requiere_aclaracion": true.
3. For "consulta": set "consulta_periodo" ("ANUALIZADO" or month in Spanish uppercase like "DICIEMBRE") and optional "consulta_tipo" (exact VALID_TYPE or null).
4. Write "respuesta_agente" STRICTLY in {idioma_respuesta}.
5. Return ONLY valid JSON (no markdown fences):
{{
  "intencion": "registro|consulta|aclaracion",
  "idioma_detectado": "es|en|pt|fr|de|it|ja|zh",
  "respuesta_agente": "...",
  "requiere_aclaracion": false,
  "ambiguedades": [],
  "consulta_periodo": "ANUALIZADO",
  "consulta_tipo": null,
  "movimientos": [
    {{
      "fecha": "YYYY-MM-DD",
      "tipo": "...",
      "concepto": "...",
      "medio_pago": "...",
      "importe": 0,
      "descripcion": "..."
    }}
  ]
}}

USER_TEXT:
{texto}
"""

_REGLAS_CATEGORIA = [
    (("uber", "didi", "indriver", "taxi", "bus", "buses", "metro", "transport", "transporte", "gasolina"),
     "COSTO DE VIDA", "transporte"),
    (("delivery", "rappi", "domicilio", "restaurante", "restaurant", "comida fuera", "dinner", "cena", "pizza"),
     "COSTOS NO ESENCIALES", "comidas fuera"),
    (("cerveza", "cervezas", "beer", "alcohol", "fiesta", "party", "licor", "bar"),
     "COSTOS NO ESENCIALES", "alcohol"),
    (("netflix", "spotify", "streaming", "cine", "cinema", "entretenimiento", "entertainment"),
     "COSTOS NO ESENCIALES", "entretenimiento"),
    (("cafe", "coffee", "snack"), "COSTOS NO ESENCIALES", "cafes"),
    (("almuerzo", "desayuno", "supermercado", "mercado", "groceries", "alimentacion", "food", "comida"),
     "COSTO DE VIDA", "alimentacion"),
    (("arriendo", "alquiler", "renta", "rent", "vivienda", "agua", "luz", "internet"),
     "COSTO DE VIDA", "vivienda"),
    (("asesoria", "freelance", "independiente", "consultoria", "tutoria", "estadistica", "finanzas", "clase"),
     "INGRESOS", "independiente"),
    (("sueldo", "salario", "nomina", "salary", "payroll", "salaire"), "INGRESOS", "sueldo"),
    (("emergencia", "emergency"), "AHORRO", "emergencia"),
]


class AgenteFinancieroIA:
    """Orquesta transcripción de voz y extracción estructurada de entidades financieras."""

    def __init__(self, cliente_ia: Optional[ClienteIA] = None):
        self.ia = cliente_ia or ClienteIA()

    @staticmethod
    def _extraer_json(raw: str) -> dict:
        s = (raw or "").strip()
        if s.startswith("```"):
            s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.IGNORECASE)
            s = re.sub(r"\s*```$", "", s)
        ini, fin = s.find("{"), s.rfind("}")
        if ini >= 0 and fin > ini:
            s = s[ini : fin + 1]
        return json.loads(s)

    @staticmethod
    def _detectar_idioma(texto: str, hint: str = "") -> str:
        mapa = {
            "es": "Spanish", "en": "English", "pt": "Portuguese", "fr": "French",
            "de": "German", "it": "Italian", "ja": "Japanese", "zh": "Chinese",
        }
        if hint and hint.lower() in mapa:
            return mapa[hint.lower()]
        nt = " " + norm_txt(texto) + " "
        if any(w in nt for w in (" yesterday ", " i paid ", " i spent ", " received ", " how much ", " summary ")):
            return "English"
        if any(w in nt for w in (" hoje ", " ontem ", " gastei ", " guardei ", " recebi ")):
            return "Portuguese"
        if any(w in nt for w in (" aujourd'hui ", " hier ", " j'ai ", " depense ", " especes ")):
            return "French"
        return "Spanish"

    @staticmethod
    def _match_catalogo(valor: str, opciones: List[str], default: str = "") -> str:
        if not opciones:
            return valor.strip() or default
        val = str(valor or "").strip()
        if val in opciones:
            return val
        nv = norm_txt(val)
        if not nv:
            return default or opciones[0]
        for op in opciones:
            if norm_txt(op) == nv or nv in norm_txt(op) or norm_txt(op) in nv:
                return op
        alias_mp = {
            "cash": "Efectivo", "dinheiro": "Efectivo", "especes": "Efectivo", "bar": "Efectivo",
            "mercadopago": "Mercado pago", "rappipay": "Rappi Pay",
        }
        for k, target in alias_mp.items():
            if k in nv:
                for op in opciones:
                    if norm_txt(op) == norm_txt(target):
                        return op
        return default or opciones[0]

    def _refinar_categoria(self, tipo: str, concepto: str, pista: str, cats_db: Dict[str, List[str]]) -> Tuple[str, str]:
        nt = norm_txt(pista)
        for kws, t_target, c_sub in _REGLAS_CATEGORIA:
            if any(re.search(rf"\b{re.escape(kw)}\b", nt) for kw in kws):
                if (tipo == "INGRESOS") != (t_target == "INGRESOS"):
                    continue
                cats = cats_db.get(t_target) or []
                matched = next((c for c in cats if c_sub in norm_txt(c)), "")
                if matched:
                    return t_target, matched
        return tipo, concepto

    def normalizar_movimientos(
        self,
        raw_movs: list,
        cats_db: Dict[str, List[str]],
        mps_db: List[str],
        hoy: dt.date,
        texto_usuario: str = "",
    ) -> List[dict]:
        out = []
        mp_def = "Efectivo" if "Efectivo" in mps_db else (mps_db[0] if mps_db else "Efectivo")
        usar_todo = len(raw_movs or []) == 1
        for item in raw_movs or []:
            if not isinstance(item, dict):
                continue
            try:
                imp = parsear_importe(item.get("importe"))
            except Exception:
                continue

            fecha_str = str(item.get("fecha") or "").strip()[:10]
            try:
                dt.datetime.strptime(fecha_str, "%Y-%m-%d")
            except ValueError:
                fecha_str = hoy.isoformat()

            tipo_raw = norm_txt(item.get("tipo", ""))
            tipo = "COSTO DE VIDA"
            for t in TIPOS_MOVIMIENTO:
                if tipo_raw == norm_txt(t) or tipo_raw in norm_txt(t) or norm_txt(t) in tipo_raw:
                    tipo = t
                    break
            if any(w in tipo_raw for w in ("income", "ingres", "revenue", "receita", "salaire")):
                tipo = "INGRESOS"
            elif any(w in tipo_raw for w in ("non", "no esenc", "caprich", "discretionary")):
                tipo = "COSTOS NO ESENCIALES"
            elif any(w in tipo_raw for w in ("saving", "ahorr", "poupanca", "epargne")):
                tipo = "AHORRO"
            elif any(w in tipo_raw for w in ("debt", "deud", "divida", "dette", "credit")):
                tipo = "DEUDA"

            if tipo != "INGRESOS":
                imp = abs(imp)

            cats = cats_db.get(tipo) or []
            concepto = self._match_catalogo(item.get("concepto", ""), cats, default=(cats[0] if cats else "Otros"))
            desc = str(item.get("descripcion") or "").strip() or norm_txt(concepto).title()
            pista = f"{desc} {item.get('concepto', '')} {texto_usuario if usar_todo else ''}"
            tipo, concepto = self._refinar_categoria(tipo, concepto, pista, cats_db)
            medio = self._match_catalogo(item.get("medio_pago", ""), mps_db, default=mp_def)

            out.append({
                "fecha": fecha_str,
                "tipo": tipo,
                "concepto": concepto,
                "medio_pago": medio,
                "importe": round(imp, 2),
                "descripcion": desc[:120],
            })
        return out

    def _fallback_local(
        self,
        texto: str,
        cats_db: Dict[str, List[str]],
        mps_db: List[str],
        hoy: dt.date,
    ) -> dict:
        nt = norm_txt(texto)
        if any(w in nt for w in ("resumen", "balance", "cuanto llevo", "como van", "alertas", "summary", "how much")):
            mes = next((m for m in MESES if m.lower() in nt), "ANUALIZADO")
            return {
                "intencion": "consulta",
                "idioma_detectado": "es",
                "respuesta_agente": f"Consultando el resumen financiero de {mes}.",
                "requiere_aclaracion": False,
                "ambiguedades": [],
                "consulta_periodo": mes,
                "consulta_tipo": None,
                "movimientos": [],
            }

        m_num = re.search(r"(-?\d+(?:[.,]\d{3})*(?:[.,]\d{1,2})?\s*(?:k|mil|m|millones)?)", nt)
        if not m_num:
            return {
                "intencion": "aclaracion",
                "idioma_detectado": "es",
                "respuesta_agente": "No detecté el monto de la operación. ¿Cuánto fue el importe y qué medio de pago usaste?",
                "requiere_aclaracion": True,
                "ambiguedades": ["Falta especificar el monto numérico."],
                "consulta_periodo": "ANUALIZADO",
                "consulta_tipo": None,
                "movimientos": [],
            }

        imp = parsear_importe(m_num.group(1))
        fecha = hoy - dt.timedelta(days=1) if any(w in nt for w in ("ayer", "yesterday", "ontem", "hier")) else hoy
        tipo = "INGRESOS" if any(w in nt for w in ("pagaron", "cobre", "recibi", "ingreso", "earned", "received", "salary")) else "COSTO DE VIDA"
        if any(w in nt for w in ("ahorr", "save", "savings")):
            tipo = "AHORRO"
        elif any(w in nt for w in ("deuda", "prestamo", "debt", "loan")):
            tipo = "DEUDA"
        elif any(w in nt for w in ("delivery", "cerveza", "alcohol", "fiesta", "ropa", "netflix", "beer")):
            tipo = "COSTOS NO ESENCIALES"

        movs = self.normalizar_movimientos(
            [{"fecha": fecha.isoformat(), "tipo": tipo, "concepto": "", "medio_pago": "", "importe": imp, "descripcion": texto.strip()[:80]}],
            cats_db, mps_db, hoy, texto_usuario=texto,
        )
        return {
            "intencion": "registro",
            "idioma_detectado": "auto",
            "respuesta_agente": f"Detecté {len(movs)} operación(es) en modo local.",
            "requiere_aclaracion": False,
            "ambiguedades": [],
            "consulta_periodo": "ANUALIZADO",
            "consulta_tipo": None,
            "movimientos": movs,
        }

    def interpretar_mensaje(
        self,
        texto: str,
        cats_db: Dict[str, List[str]],
        mps_db: List[str],
        modelo_ia: str = OPENCODE_DEFAULT,
        idioma_respuesta: str = "Mismo idioma del usuario",
        idioma_whisper: str = "",
    ) -> Tuple[dict, str]:
        hoy = dt.date.today()
        ayer = hoy - dt.timedelta(days=1)
        dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        regla_lang = (
            self._detectar_idioma(texto, idioma_whisper)
            if idioma_respuesta == "Mismo idioma del usuario"
            else idioma_respuesta
        )
        prompt = PLANTILLA_NLU_FINANCIERO.format(
            hoy=hoy.isoformat(),
            ayer=ayer.isoformat(),
            dia_semana=dias[hoy.weekday()],
            idioma_respuesta=regla_lang,
            catalogos_json=json.dumps(cats_db, ensure_ascii=False),
            medios_json=json.dumps(mps_db, ensure_ascii=False),
            texto=texto.strip()[:4000],
        )

        try:
            bruto, aviso = self.ia.generar(prompt, modelo=modelo_ia, timeout=120)
            obj = self._extraer_json(bruto)
            movs = self.normalizar_movimientos(obj.get("movimientos") or [], cats_db, mps_db, hoy, texto_usuario=texto)
            intencion = str(obj.get("intencion") or ("registro" if movs else "aclaracion")).lower()
            if movs and intencion == "aclaracion":
                intencion = "registro"
            return {
                "intencion": intencion,
                "idioma_detectado": str(obj.get("idioma_detectado") or idioma_whisper or "auto"),
                "respuesta_agente": str(obj.get("respuesta_agente") or "").strip() or "Procesado.",
                "requiere_aclaracion": bool(obj.get("requiere_aclaracion", False)) and not movs,
                "ambiguedades": list(obj.get("ambiguedades") or []),
                "consulta_periodo": str(obj.get("consulta_periodo") or "ANUALIZADO").upper(),
                "consulta_tipo": obj.get("consulta_tipo"),
                "movimientos": movs,
            }, aviso
        except Exception as exc:
            return self._fallback_local(texto, cats_db, mps_db, hoy), f"IA offline ({exc}). Se usó detector local."

    def procesar_audio(
        self,
        rutas_audio: List[str],
        cats_db: Dict[str, List[str]],
        mps_db: List[str],
        modelo_whisper: str = "base",
        idioma_audio: Optional[str] = None,
        modelo_ia: str = OPENCODE_DEFAULT,
        idioma_respuesta: str = "Mismo idioma del usuario",
    ) -> Tuple[str, dict, str]:
        """Consolida audio, transcribe con Whisper y extrae intención/entidades."""
        tmp_dir = tempfile.mkdtemp(prefix="fgps_audio_")
        try:
            wav_out = os.path.join(tmp_dir, "consolidado.wav")
            consolidar_audios(rutas_audio, os.path.join(tmp_dir, "parts"), wav_out)
            texto, lang_det = transcribir_audio_con_idioma(wav_out, modelo=modelo_whisper, idioma=idioma_audio)
            if not texto.strip():
                raise RuntimeError("No se detectó voz entendible en el audio.")
            res, aviso = self.interpretar_mensaje(
                texto, cats_db, mps_db, modelo_ia=modelo_ia,
                idioma_respuesta=idioma_respuesta, idioma_whisper=lang_det,
            )
            return texto, res, aviso
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)
