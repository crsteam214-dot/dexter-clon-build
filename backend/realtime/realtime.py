#!/usr/bin/env python3
"""Puente realtime / STT / TTS del clon Dexter — v3 (TRABAJADOR 3).

Python 3 stdlib UNICAMENTE (no hay `websockets` ni `websocket-client` en
esta VM: comprobado 2026-12-06, ambos `ModuleNotFoundError`). Por eso el
cliente WebSocket es una implementacion minima RFC 6455 sobre `socket` +
`ssl` (handshake, frames con mascara de cliente, ping/pong, close), y los
mocks locales son un servidor WS minimo propio + `http.server`.

Canales (protocolo EXACTO extraido del JS del cliente 3.5.3; citas
file:line en README-realtime.md):
  R01 OpenAI STT   wss://api.openai.com/v1/realtime?intent=transcription
                   header Authorization: Bearer <OPENAI_API_KEY>
                   session.update transcription / gpt-4o-transcribe / 24 kHz
                   server_vad 0.7 / 350 ms / 600 ms; flush de audio cada 40 ms.
  R02 xAI realtime wss://api.x.ai/v1/realtime?model=grok-voice-latest
                   [&conversation_id=...], subprotocolo
                   `xai-client-secret.<clave efimera>` (SIN Authorization).
                   session.update: voz perseus, turn_detection null,
                   audio in PCM 48 kHz / grok-transcribe, out PCM 24 kHz,
                   speed 1.1; heartbeat ping 15 s.
  R03 Inworld TTS  POST https://api.inworld.ai/tts/v1/voice:stream
                   Authorization: Basic <INWORLD_API_KEY> (main.js:38212;
                   el cliente pasa la key tal cual en el campo apiKeyBase64,
                   main.js:38362 — el nombre engana, NO va en base64);
                   NDJSON {result:{audioContent:
                   base64 de un WAV}}; WAV LINEAR16 48 kHz; voz Mark,
                   modelo inworld-tts-1.5-mini, temperature 0.7, speakingRate
                   clamp 0.5-1.5 (def. 1).
  B97 free-voice   POST /dexter-chat/voice-turn {} -> {ok, live, key, turnId}
                   y luego WSS a la misma URL que R01 con subprotocolos
                   ["realtime", "openai-insecure-api-key.<key>"]; commit al
                   final; uso POST /dexter-chat/voice-turn/usage
                   {turnId, seconds = sentSamples / 24000}.

Modos:
  - CON claves por entorno (OPENAI_API_KEY / INWORLD_API_KEY / XAI_API_KEY)
    el puente reenvia al proveedor real.
  - SIN claves sirve MOCKS LOCALES que reproducen el protocolo exacto
    (handshake, eventos, audio de prueba, NDJSON). Todo lo mock lleva la
    marca "mock": true / "[MOCK]" y NUNCA se hace pasar por real.

Reglas de secretos: ningun valor de clave se imprime ni se registra.
Solo presencia (booleano). Las claves se leen de `os.environ` en el
momento de conectar, nunca se guardan en disco.

Uso como modulo:
    from realtime import RealtimeBridge
    b = RealtimeBridge()                       # real si hay claves
    b.stt_transcribe(pcm16_24k)               # -> str (o MockTranscript)
    list(b.tts_speak("hola"))                 # -> [(pcm_bytes, 48000), ...]
    b.xai_response_create("di hola")          # -> dict con transcript+audio
Uso CLI:
    python3 realtime.py --check-keys
    python3 realtime.py --selftest            # mocks locales, sin claves
    python3 realtime.py --serve-mock all --port 18700   # mocks en 127.0.0.1
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import http.client
import json
import math
import os
import secrets
import socket
import ssl
import struct
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ---------------------------------------------------------------- constantes
OPENAI_STT_URL = "wss://api.openai.com/v1/realtime?intent=transcription"
XAI_REALTIME_URL = "wss://api.x.ai/v1/realtime"
INWORLD_TTS_URL = "https://api.inworld.ai/tts/v1/voice:stream"

STT_MODEL = "gpt-4o-transcribe"
STT_LANGUAGE = "en"
STT_SAMPLE_RATE = 24000            # PCM 24 kHz (main.js:31491+ / :31572)
STT_VAD_THRESHOLD = 0.7
STT_VAD_PREFIX_PADDING_MS = 350
STT_VAD_SILENCE_MS = 600
STT_FLUSH_MS = 40                  # main.js:31802-31808 (setTimeout 40)
STT_PING_S = 15

XAI_MODEL = "grok-voice-latest"
XAI_VOICE = "perseus"
XAI_VOICE_FALLBACK = "rex"
# Endpoint PUBLICO verificado en docs.x.ai (ephemeral-tokens, 2026-11-23):
# POST https://api.x.ai/v1/realtime/client_secrets
# {"expires_after": {"seconds": 300}}; NO admite "session" ni
# "expires_after.anchor". Respuesta {value, expires_at} (NO VERIFICADA
# en vivo aqui — ver ../xai-efimera-v6.md §4.2). La URL se puede
# sobreescribir con DEXTER_CLON_XAI_CLIENT_SECRETS_URL (tests con mock).
XAI_CLIENT_SECRETS_URL = os.environ.get(
    "DEXTER_CLON_XAI_CLIENT_SECRETS_URL",
    "https://api.x.ai/v1/realtime/client_secrets")
XAI_TRANSCRIBE_MODEL = "grok-transcribe"
XAI_INPUT_RATE = 48000             # vr = 48e3 (index:110775)
XAI_OUTPUT_RATE = 24000            # rc = 24e3 (index:110776)
XAI_OUTPUT_SPEED = 1.1
XAI_REASONING_EFFORT = "high"      # reasoningEffort por defecto (index:111107+)
XAI_PING_S = 15                    # heartbeat ping 15 s (worker)
XAI_HANDSHAKE_TIMEOUT_S = 15       # worker: handshakeTimeout 15 s
XAI_MAX_PAYLOAD = 16 * 1024 * 1024  # worker: maxPayload 16 MB
XAI_TEXT_FRAME_MAX = 2 * 1024 * 1024   # worker: marco de texto 2 MB
XAI_BINARY_FRAME_MAX = 1024 * 1024     # worker: marco binario 1 MB
XAI_QUEUE_MAX = 2 * 1024 * 1024        # worker: cola 2 MB

TTS_VOICE_DEFAULT = "Mark"         # env INWORLD_VOICE_ID
TTS_MODEL_DEFAULT = "inworld-tts-1.5-mini"  # env INWORLD_MODEL_ID
TTS_SAMPLE_RATE = 48000
TTS_TEMPERATURE_DEFAULT = 0.7
TTS_SPEED_DEFAULT = 1.0
TTS_SPEED_MIN, TTS_SPEED_MAX = 0.5, 1.5

FREE_VOICE_RATE = 24000            # v3 = 24e3 (index:106485)
FREE_VOICE_FLUSH_SAMPLES = 2400    # cGe = 2400 (100 ms a 24 kHz)
FREE_VOICE_END_TIMEOUT_MS = 1500   # x3 = 1500 (+3500 si aun conectando)

MOCK_TRANSCRIPT = "[MOCK] hola, esto es una transcripción de prueba"
MOCK_XAI_TRANSCRIPT = "[MOCK] Hola, soy Dexter (mock local)."
MOCK_TTS_TEXT = "[MOCK] audio de prueba"
MOCK_SESSION_ID = "sess_mock_0001"
MOCK_RESPONSE_ID = "resp_mock_0001"


class MissingKeyError(RuntimeError):
    """Falta la clave de entorno del proveedor (sin mock configurado)."""


class RealtimeError(RuntimeError):
    """Error de protocolo / transporte realtime (real o mock)."""


# ------------------------------------------------------- constructores puros
def build_stt_session_update(language: str = STT_LANGUAGE,
                             prompt: str | None = None) -> dict:
    """session.update EXACTO de R01 (main.js:31564-31590)."""
    transcription: dict = {"model": STT_MODEL, "language": language}
    if prompt:
        transcription["prompt"] = prompt
    return {
        "type": "session.update",
        "session": {
            "type": "transcription",
            "include": ["item.input_audio_transcription.logprobs"],
            "audio": {
                "input": {
                    "format": {"type": "audio/pcm", "rate": STT_SAMPLE_RATE},
                    "noise_reduction": {"type": "near_field"},
                    "transcription": transcription,
                    "turn_detection": {
                        "type": "server_vad",
                        "threshold": STT_VAD_THRESHOLD,
                        "prefix_padding_ms": STT_VAD_PREFIX_PADDING_MS,
                        "silence_duration_ms": STT_VAD_SILENCE_MS,
                    },
                },
            },
        },
    }


def build_xai_session_update(instructions: str = "",
                             voice: str = XAI_VOICE,
                             tools: list | None = None,
                             reasoning_effort: str = XAI_REASONING_EFFORT,
                             resumption_enabled: bool = False,
                             language_hint: str = "en",
                             input_rate: int = XAI_INPUT_RATE,
                             output_rate: int = XAI_OUTPUT_RATE,
                             speed: float = XAI_OUTPUT_SPEED) -> dict:
    """session.update EXACTO de R02 (index:115580-115601).

    reasoning: solo si effort != 'off'. resumption: solo si activado.
    turn_detection: null (el cliente hace VAD local, no server_vad).
    La firma JSON de session se usa para deduplicar reenvios
    (lastSentSessionSignature, index:11603)."""
    session: dict = {"instructions": instructions}
    if reasoning_effort != "off":
        session["reasoning"] = {"effort": reasoning_effort}
    if resumption_enabled:
        session["resumption"] = {"enabled": True}
    session["voice"] = voice
    if tools:
        session["tools"] = tools
    session["turn_detection"] = None
    session["audio"] = {
        "input": {
            "format": {"type": "audio/pcm", "rate": input_rate},
            "transcription": {"model": XAI_TRANSCRIBE_MODEL,
                              "language_hint": language_hint},
        },
        "output": {"format": {"type": "audio/pcm", "rate": output_rate},
                   "speed": speed},
    }
    return {"type": "session.update", "session": session}


def session_signature(session_update: dict) -> str:
    """Firma de deduplicacion del cliente (index:11603)."""
    return json.dumps(session_update["session"], sort_keys=True,
                      separators=(",", ":"))


def build_tts_request(text: str, voice_id: str | None = None,
                      model_id: str | None = None,
                      temperature: float = TTS_TEMPERATURE_DEFAULT,
                      speaking_rate: float = TTS_SPEED_DEFAULT,
                      sample_rate_hz: int = TTS_SAMPLE_RATE) -> dict:
    """Cuerpo POST EXACTO de R03 (main.js:38180-38200 + :38330-38340).

    speaking_rate se clamp a [0.5, 1.5]; temperature/speakingRate se
    omiten (None) si no son numero, como hace aoe() en el cliente."""
    return {
        "text": text,
        "voiceId": (voice_id or os.environ.get("INWORLD_VOICE_ID")
                    or TTS_VOICE_DEFAULT),
        "modelId": (model_id or os.environ.get("INWORLD_MODEL_ID")
                    or TTS_MODEL_DEFAULT),
        "audioConfig": {
            "audioEncoding": "LINEAR16",
            "sampleRateHertz": sample_rate_hz,
            "temperature": temperature if isinstance(temperature, (int, float))
                           else None,
            "speakingRate": max(TTS_SPEED_MIN, min(TTS_SPEED_MAX, speaking_rate))
                            if isinstance(speaking_rate, (int, float)) else None,
        },
    }


def build_xai_protocols(ephemeral_key: str) -> list[str]:
    """Subprotocolo xAI (index:114997): ['xai-client-secret.<clave>']."""
    return [f"xai-client-secret.{ephemeral_key}"]


def mint_xai_ephemeral_key(api_key: str | None = None,
                           expires_seconds: int = 300) -> dict:
    """Acuña una efímera xAI (docs.x.ai, ephemeral-tokens, 2026-11-23).
    POST {XAI_CLIENT_SECRETS_URL} {"expires_after": {"seconds": N}} con
    Authorization Bearer <XAI_API_KEY>. Devuelve el objeto xAI
    ({"value": ..., "expires_at": ...}, forma NO VERIFICADA en vivo).
    No envía 'session' ni 'expires_after.anchor' (docs: no soportados).
    Lanza MissingKeyError sin XAI_API_KEY; RuntimeError si xAI no
    devuelve 'value' o responde >= 400."""
    import urllib.error as _urlerr
    import urllib.request as _urlreq
    key = api_key or os.environ.get("XAI_API_KEY")
    if not key:
        raise MissingKeyError("Missing XAI_API_KEY (para acuñar efímera)")
    req = _urlreq.Request(
        XAI_CLIENT_SECRETS_URL,
        data=json.dumps({"expires_after": {"seconds": expires_seconds}}
                      ).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + key})
    try:
        with _urlreq.urlopen(req, timeout=30) as resp:
            obj = json.loads(resp.read().decode("utf-8", "replace"))
    except _urlerr.HTTPError as e:
        raise RuntimeError(f"xAI client_secrets: HTTP {e.code}") from e
    value = obj.get("value") if isinstance(obj, dict) else None
    if not value:
        raise RuntimeError("xAI client_secrets: sin 'value' en respuesta")
    return obj


def build_free_voice_protocols(key: str) -> list[str]:
    """Subprotocolos free-voice B97 (index:106613):
    ["realtime", "openai-insecure-api-key.<key>"]."""
    return ["realtime", f"openai-insecure-api-key.{key}"]


def voice_turn_usage_seconds(sent_samples: int,
                             rate: int = FREE_VOICE_RATE) -> float:
    """Segundos de uso B98 (index:106719): sentSamples / 24000, 2 decimales."""
    return round(sent_samples / rate, 2)


def pcm16_b64(pcm: bytes) -> str:
    return base64.b64encode(pcm).decode("ascii")


def b64_pcm16(b64: str) -> bytes:
    return base64.b64decode(b64, validate=True)


def float32_to_pcm16_b64(chunks: list) -> str:
    """Puerto de w3() (index:106446-106462): Float32 [-1,1] -> PCM16 LE base64.

    Negativos *32768, positivos *32767, little-endian."""
    out = bytearray()
    for chunk in chunks:
        for v in chunk:
            c = max(-1.0, min(1.0, float(v)))
            out += struct.pack("<h", int(c * 32768) if c < 0
                               else int(c * 32767))
    return base64.b64encode(bytes(out)).decode("ascii")


def parse_wav_header(data: bytes) -> dict | None:
    """Puerto de soe() (main.js:38147-38175): parsea cabecera WAV.

    Devuelve {sampleRateHz, pcmOffset, pcmBytes} o None si no es WAV
    RIFF/WAVE valido de >= 44 B. sampleRateHz por defecto 48000 si el
    chunk fmt no lo trae (n || 48e3 en el cliente)."""
    if (not data or len(data) < 44 or data[0:4] != b"RIFF"
            or data[8:12] != b"WAVE"):
        return None
    pos, sample_rate = 12, 0
    while pos + 8 <= len(data):
        tag = data[pos:pos + 4].decode("ascii", "replace")
        size = struct.unpack_from("<I", data, pos + 4)[0]
        start = pos + 8
        if start + size > len(data):
            break
        if tag == "fmt " and size >= 16:
            sample_rate = struct.unpack_from("<I", data, start + 4)[0]
        if tag == "data":
            return {"sampleRateHz": sample_rate or 48000,
                    "pcmOffset": start, "pcmBytes": size}
        pos = start + size + (size % 2)
    return None


def make_wav_pcm16(pcm: bytes, sample_rate: int = TTS_SAMPLE_RATE) -> bytes:
    """WAV PCM16 mono minimo (44 B de cabecera) para los mocks TTS."""
    n = len(pcm)
    header = (b"RIFF" + struct.pack("<I", 36 + n) + b"WAVE" + b"fmt "
              + struct.pack("<IHHIIHH", 16, 1, 1, sample_rate,
                            sample_rate * 2, 2, 16) + b"data"
              + struct.pack("<I", n))
    return header + pcm


def sine_pcm16(freq: float = 440.0, seconds: float = 0.2,
               sample_rate: int = 24000, amplitude: float = 0.5) -> bytes:
    """Audio de prueba determinista: seno PCM16 LE mono."""
    n = int(seconds * sample_rate)
    return b"".join(
        struct.pack("<h", int(amplitude * 32767
                              * math.sin(2 * math.pi * freq * i / sample_rate)))
        for i in range(n))


def ndjson_audio_content(line: str) -> str | None:
    """Puerto de ooe() (main.js:38176-38184): extrae result.audioContent
    de una linea NDJSON; None si no es JSON valido o no hay audio."""
    try:
        obj = json.loads(line)
    except (ValueError, TypeError):
        return None
    content = (obj or {}).get("result", {}).get("audioContent")
    return content if isinstance(content, str) else None


def key_status() -> dict:
    """Solo presencia (booleano) de cada clave; NUNCA los valores."""
    return {name: bool(os.environ.get(name)) for name in
            ("OPENAI_API_KEY", "INWORLD_API_KEY", "XAI_API_KEY")}


def channel_mode(channel: str, mock_available: bool = False) -> str:
    """'real' si hay clave del canal, 'mock' si hay mock local, si no
    'sin_clave' (el puente rechazara con MissingKeyError)."""
    need = {"stt": "OPENAI_API_KEY", "xai": "XAI_API_KEY",
            "tts": "INWORLD_API_KEY", "free_voice": "OPENAI_API_KEY"}[channel]
    if os.environ.get(need):
        return "real"
    return "mock" if mock_available else "sin_clave"


# ------------------------------------------------------- cliente WS minimo
class WSClient:
    """Cliente WebSocket RFC 6455 minimo (stdlib): handshake HTTP Upgrade,
    frames de texto/binario con mascara (obligatoria en cliente), ping/pong
    automatico, close. Sin dependencias externas."""

    def __init__(self, url: str, protocols: list[str] | None = None,
                 headers: dict | None = None, timeout: float = 15.0):
        self.url = url
        self.protocols = protocols or []
        self.headers = headers or {}
        self.timeout = timeout
        self.sock: socket.socket | None = None
        self._buf = bytearray()
        self.negotiated_protocol: str | None = None

    def connect(self) -> "WSClient":
        parts = urllib.parse.urlparse(self.url)
        assert parts.scheme in ("ws", "wss"), f"esquema WS no soportado: {parts.scheme}"
        host, port = parts.hostname, parts.port or (443 if parts.scheme == "wss" else 80)
        path = parts.path or "/"
        if parts.query:
            path += "?" + parts.query
        raw = socket.create_connection((host, port), timeout=self.timeout)
        if parts.scheme == "wss":
            ctx = ssl.create_default_context()
            raw = ctx.wrap_socket(raw, server_hostname=host)
        raw.settimeout(self.timeout)
        key = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
        req_lines = [f"GET {path} HTTP/1.1", f"Host: {host}:{port}",
                     "Upgrade: websocket", "Connection: Upgrade",
                     f"Sec-WebSocket-Key: {key}", "Sec-WebSocket-Version: 13"]
        if self.protocols:
            req_lines.append("Sec-WebSocket-Protocol: " + ", ".join(self.protocols))
        for k, v in self.headers.items():
            req_lines.append(f"{k}: {v}")
        raw.sendall(("\r\n".join(req_lines) + "\r\n\r\n").encode("ascii"))
        resp = b""
        while b"\r\n\r\n" not in resp:
            chunk = raw.recv(4096)
            if not chunk:
                raise RealtimeError("handshake WS: conexion cerrada por el peer")
            resp += chunk
        head = resp.split(b"\r\n\r\n", 1)[0].decode("latin-1")
        lines = head.split("\r\n")
        if "101" not in lines[0]:
            raise RealtimeError(f"handshake WS rechazado: {lines[0][:200]}")
        accept = hashlib.sha1(
            (key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")
        ).digest()
        expected = base64.b64encode(accept).decode("ascii")
        hdrs = dict(ln.split(": ", 1) for ln in lines[1:] if ": " in ln)
        if hdrs.get("Sec-WebSocket-Accept", "") != expected:
            raise RealtimeError("handshake WS: Sec-WebSocket-Accept invalido")
        self.negotiated_protocol = hdrs.get("Sec-WebSocket-Protocol")
        self.sock = raw
        self._buf = bytearray(resp.split(b"\r\n\r\n", 1)[1])
        return self

    def _read_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self.sock.recv(min(65536, n - len(self._buf)))
            if not chunk:
                raise RealtimeError("WS cerrado durante la lectura")
            self._buf += chunk
        out, self._buf = bytes(self._buf[:n]), self._buf[n:]
        return out

    def _send_frame(self, opcode: int, payload: bytes):
        mask = secrets.token_bytes(4)
        header = bytearray([0x80 | opcode])
        ln = len(payload)
        if ln < 126:
            header.append(0x80 | ln)
        elif ln < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", ln)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", ln)
        header += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def send_text(self, text: str):
        self._send_frame(0x1, text.encode("utf-8"))

    def send_json(self, obj: dict):
        self.send_text(json.dumps(obj, separators=(",", ":")))

    def send_binary(self, data: bytes):
        self._send_frame(0x2, data)

    def ping(self):
        self._send_frame(0x9, b"")

    def close(self, code: int = 1000, reason: str = ""):
        try:
            self._send_frame(0x8, struct.pack(">H", code) + reason.encode("utf-8"))
            self.sock.close()
        except Exception:
            pass
        finally:
            self.sock = None

    def recv(self, timeout: float | None = None) -> tuple[bool, bytes]:
        """Devuelve (es_binario, payload) de un mensaje completo.
        Responde pong a ping y reensambla fragmentos. Lanza
        RealtimeError en close o TimeoutError en timeout."""
        if timeout is not None:
            self.sock.settimeout(timeout)
        parts, is_binary = bytearray(), False
        while True:
            b1, b2 = self._read_exact(2)
            fin, opcode = bool(b1 & 0x80), b1 & 0x0F
            ln = b2 & 0x7F
            if ln == 126:
                ln = struct.unpack(">H", self._read_exact(2))[0]
            elif ln == 127:
                ln = struct.unpack(">Q", self._read_exact(8))[0]
            if b2 & 0x80:
                mask = self._read_exact(4)
            else:
                mask = None
            payload = self._read_exact(ln)
            if mask:
                payload = bytes(c ^ mask[i % 4] for i, c in enumerate(payload))
            if opcode == 0x9:      # ping -> pong
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:      # pong: ignorar
                continue
            if opcode == 0x8:      # close
                code = struct.unpack(">H", payload[:2])[0] if len(payload) >= 2 else 1005
                raise RealtimeError(f"WS cerrado por el peer (code {code})")
            if opcode in (0x1, 0x2):
                is_binary = opcode == 0x2
                parts += payload
            elif opcode == 0x0:
                parts += payload
            else:
                raise RealtimeError(f"WS opcode no soportado: {opcode}")
            if fin:
                return is_binary, bytes(parts)


# ------------------------------------------------------- servidor WS mock
def _ws_accept(key: str) -> str:
    return base64.b64encode(hashlib.sha1(
        (key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")
    ).digest()).decode("ascii")


class _MockWSConnection:
    """Una conexion WS aceptada por un mock: frames sin mascara (servidor),
    ping->pong, close con eco."""

    def __init__(self, conn: socket.socket, protocols: list[str]):
        self.conn = conn
        self.protocols = protocols
        self._buf = bytearray()
        self.closed = False

    def _read_exact(self, n: int) -> bytes | None:
        while len(self._buf) < n:
            try:
                chunk = self.conn.recv(min(65536, n - len(self._buf)))
            except OSError:
                return None
            if not chunk:
                return None
            self._buf += chunk
        out, self._buf = bytes(self._buf[:n]), self._buf[n:]
        return out

    def send_text(self, text: str):
        self._send_frame(0x1, text.encode("utf-8"))

    def send_json(self, obj: dict):
        self.send_text(json.dumps(obj, separators=(",", ":")))

    def _send_frame(self, opcode: int, payload: bytes):
        header = bytearray([0x80 | opcode])
        ln = len(payload)
        if ln < 126:
            header.append(ln)
        elif ln < 65536:
            header.append(126)
            header += struct.pack(">H", ln)
        else:
            header.append(127)
            header += struct.pack(">Q", ln)
        self.conn.sendall(bytes(header) + payload)

    def recv_message(self) -> tuple[bool, bytes] | None:
        """Un mensaje completo o None al cerrar. Fragmentos reensamblados."""
        parts, is_binary = bytearray(), False
        while True:
            head = self._read_exact(2)
            if head is None:
                return None
            b1, b2 = head
            fin, opcode = bool(b1 & 0x80), b1 & 0x0F
            ln = b2 & 0x7F
            if ln == 126:
                raw = self._read_exact(2)
                if raw is None:
                    return None
                ln = struct.unpack(">H", raw)[0]
            elif ln == 127:
                raw = self._read_exact(8)
                if raw is None:
                    return None
                ln = struct.unpack(">Q", raw)[0]
            mask = self._read_exact(4) if (b2 & 0x80) else None
            payload = self._read_exact(ln)
            if payload is None:
                return None
            if mask:
                payload = bytes(c ^ mask[i % 4] for i, c in enumerate(payload))
            if opcode == 0x9:
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:
                continue
            if opcode == 0x8:
                try:
                    self._send_frame(0x8, payload)
                except OSError:
                    pass
                self.closed = True
                return None
            if opcode in (0x1, 0x2):
                is_binary = opcode == 0x2
                parts += payload
            elif opcode == 0x0:
                parts += payload
            if fin:
                return is_binary, bytes(parts)

    def close(self):
        try:
            self.conn.close()
        except OSError:
            pass


class MockWSServer(threading.Thread):
    """Servidor WS mock en 127.0.0.1:puerto efimero. `handler(conn)` se
    ejecuta por conexion en su propio hilo. Daemon; stop() libera el puerto."""

    def __init__(self, handler, host: str = "127.0.0.1", port: int = 0):
        super().__init__(daemon=True)
        self.handler = handler
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((host, port))
        self.port = self.sock.getsockname()[1]
        self.sock.listen(8)
        self.sock.settimeout(0.5)
        self._stop = threading.Event()

    @property
    def url(self) -> str:
        return f"ws://127.0.0.1:{self.port}/"

    def run(self):
        while not self._stop.is_set():
            try:
                conn, _ = self.sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn: socket.socket):
        try:
            conn.settimeout(30)
            req = b""
            while b"\r\n\r\n" not in req:
                chunk = conn.recv(4096)
                if not chunk:
                    conn.close()
                    return
                req += chunk
            head = req.split(b"\r\n\r\n", 1)[0].decode("latin-1")
            lines = head.split("\r\n")
            hdrs = {}
            for ln in lines[1:]:
                if ": " in ln:
                    k, v = ln.split(": ", 1)
                    hdrs[k.lower()] = v
            key = hdrs.get("sec-websocket-key", "")
            requested = [p.strip() for p in
                         hdrs.get("sec-websocket-protocol", "").split(",")
                         if p.strip()]
            chosen = requested[0] if requested else None
            resp = ["HTTP/1.1 101 Switching Protocols",
                    "Upgrade: websocket", "Connection: Upgrade",
                    f"Sec-WebSocket-Accept: {_ws_accept(key)}"]
            if chosen:
                resp.append(f"Sec-WebSocket-Protocol: {chosen}")
            conn.sendall(("\r\n".join(resp) + "\r\n\r\n").encode("ascii"))
            self.handler(_MockWSConnection(conn, requested))
        except Exception:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def stop(self):
        self._stop.set()
        try:
            self.sock.close()
        except OSError:
            pass


# ------------------------------------------------------- mocks de canal
def mock_stt_handler(conn: _MockWSConnection):
    """Mock R01: session.created al conectar; session.updated al recibir
    session.update; delta+completed al recibir input_audio_buffer.commit
    (o al acumular >= 4800 B). Todo con "mock": true."""
    conn.send_json({"type": "session.created", "mock": True,
                    "session": {"id": MOCK_SESSION_ID, "type": "transcription",
                                "audio": {"input": {
                                    "transcription": {"model": STT_MODEL,
                                                      "language": STT_LANGUAGE},
                                    "turn_detection": {"type": "server_vad"}}}}})
    audio = bytearray()
    while True:
        msg = conn.recv_message()
        if msg is None:
            return
        is_bin, payload = msg
        if is_bin:
            continue
        try:
            ev = json.loads(payload.decode("utf-8"))
        except ValueError:
            continue
        typ = ev.get("type")
        if typ == "session.update":
            conn.send_json({"type": "session.updated", "mock": True,
                            "session": ev.get("session", {})})
        elif typ == "input_audio_buffer.append":
            try:
                audio += b64_pcm16(ev.get("audio", ""))
            except ValueError:
                pass
            if len(audio) >= 4800:
                _mock_stt_finish(conn)
                audio = bytearray()
        elif typ == "input_audio_buffer.commit":
            conn.send_json({"type": "input_audio_buffer.committed",
                            "mock": True})
            _mock_stt_finish(conn)
            audio = bytearray()
        elif typ == "input_audio_buffer.clear":
            audio = bytearray()


def _mock_stt_finish(conn: _MockWSConnection):
    conn.send_json({"type": "conversation.item.input_audio_transcription.delta",
                    "delta": MOCK_TRANSCRIPT, "mock": True})
    conn.send_json({"type": "conversation.item.input_audio_transcription.completed",
                    "transcript": MOCK_TRANSCRIPT, "mock": True})


def mock_xai_handler(conn: _MockWSConnection):
    """Mock R02: session.created/updated tras session.update; en
    response.create emite response.created, un delta de audio PCM 24 kHz
    (seno 440 Hz, 0.2 s), transcript delta/done y response.done; en commit
    emite la transcripcion de entrada mock."""
    audio = bytearray()
    while True:
        msg = conn.recv_message()
        if msg is None:
            return
        is_bin, payload = msg
        if is_bin:
            continue
        try:
            ev = json.loads(payload.decode("utf-8"))
        except ValueError:
            continue
        typ = ev.get("type")
        if typ == "session.update":
            conn.send_json({"type": "session.created", "mock": True,
                            "session": {"id": MOCK_SESSION_ID,
                                        "model": XAI_MODEL}})
            conn.send_json({"type": "session.updated", "mock": True,
                            "session": ev.get("session", {})})
        elif typ == "input_audio_buffer.append":
            try:
                audio += b64_pcm16(ev.get("audio", ""))
            except ValueError:
                pass
        elif typ == "input_audio_buffer.commit":
            conn.send_json({"type": "conversation.item.input_audio_transcription.completed",
                            "transcript": MOCK_TRANSCRIPT, "mock": True})
            audio = bytearray()
        elif typ == "input_audio_buffer.clear":
            audio = bytearray()
        elif typ == "response.create":
            conn.send_json({"type": "response.created", "mock": True,
                            "response": {"id": MOCK_RESPONSE_ID}})
            conn.send_json({"type": "response.output_audio.delta",
                            "response_id": MOCK_RESPONSE_ID,
                            "delta": pcm16_b64(sine_pcm16(440, 0.2, XAI_OUTPUT_RATE)),
                            "mock": True})
            conn.send_json({"type": "response.output_audio_transcript.delta",
                            "response_id": MOCK_RESPONSE_ID,
                            "delta": MOCK_XAI_TRANSCRIPT, "mock": True})
            conn.send_json({"type": "response.output_audio_transcript.done",
                            "response_id": MOCK_RESPONSE_ID,
                            "transcript": MOCK_XAI_TRANSCRIPT, "mock": True})
            conn.send_json({"type": "response.done", "mock": True,
                            "response": {"id": MOCK_RESPONSE_ID,
                                         "status": "completed"}})


class MockTTSHandler(BaseHTTPRequestHandler):
    """Mock R03: POST /tts/v1/voice:stream -> NDJSON con 2 lineas
    {result:{audioContent: base64 WAV 48 kHz}}. Sin Authorization -> 401
    (como el cliente: Missing INWORLD_API_KEY es previo, pero el mock
    HTTP responde 401 para probar el camino de error)."""
    protocol_version = "HTTP/1.1"
    last_auth: str | None = None  # ultima cabecera Authorization vista (test)

    def log_message(self, *args):  # silencio
        pass

    def do_POST(self):
        MockTTSHandler.last_auth = self.headers.get("Authorization")
        if self.path != "/tts/v1/voice:stream":
            body = json.dumps({"error": "not_found", "mock": True}).encode()
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            req = json.loads(raw.decode("utf-8") or "{}")
        except ValueError:
            req = {}
        if not self.headers.get("Authorization"):
            body = json.dumps({"error": "Missing INWORLD_API_KEY",
                               "mock": True}).encode()
            self.send_response(401)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        text = req.get("text", "")
        if not text:
            body = json.dumps({"error": "Missing text", "mock": True}).encode()
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        lines = []
        for _ in range(2):
            wav = make_wav_pcm16(sine_pcm16(440, 0.1, TTS_SAMPLE_RATE),
                                 TTS_SAMPLE_RATE)
            lines.append(json.dumps(
                {"result": {"audioContent": base64.b64encode(wav).decode()},
                 "mock": True}))
        body = ("\n".join(lines) + "\n").encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def start_mock_server(channel: str):
    """Arranca un mock local y devuelve (servidor, url_base).
    channel en {stt, xai, tts}. El llamador debe llamar a .stop() /
    .shutdown() al final (los tests lo hacen; el CLI lo hace en Ctrl-C)."""
    if channel == "stt":
        srv = MockWSServer(mock_stt_handler)
        srv.start()
        return srv, srv.url
    if channel == "xai":
        srv = MockWSServer(mock_xai_handler)
        srv.start()
        return srv, srv.url
    if channel == "tts":
        srv = ThreadingHTTPServer(("127.0.0.1", 0), MockTTSHandler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        return srv, f"http://127.0.0.1:{srv.server_address[1]}"
    raise ValueError(f"canal mock desconocido: {channel}")


# ------------------------------------------------------- puente
class RealtimeBridge:
    """Puente realtime: con claves -> proveedor real; sin claves -> mocks
    locales (si se pasan sus URLs) o MissingKeyError.

    Parametros mock_*: URLs de mocks locales (ws://127.0.0.1:PORT/ o
    http://127.0.0.1:PORT). Si no se pasan y no hay clave, el metodo
    lanza MissingKeyError con el mensaje exacto del cliente
    ("Missing OPENAI_API_KEY" / "Missing INWORLD_API_KEY")."""

    def __init__(self, mock_stt_url: str | None = None,
                 mock_xai_url: str | None = None,
                 mock_tts_url: str | None = None):
        self.mock_stt_url = mock_stt_url
        self.mock_xai_url = mock_xai_url
        self.mock_tts_url = mock_tts_url

    # -- STT (R01) ------------------------------------------------------
    def stt_connect(self, language: str = STT_LANGUAGE,
                    prompt: str | None = None) -> tuple[WSClient, bool]:
        """Conecta y envia clear + session.update. Devuelve (ws, es_mock).
        Lanza MissingKeyError sin clave ni mock."""
        if os.environ.get("OPENAI_API_KEY"):
            ws = WSClient(OPENAI_STT_URL, headers={
                "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]})
            ws.connect()
            is_mock = False
        elif self.mock_stt_url:
            ws = WSClient(self.mock_stt_url)
            ws.connect()
            is_mock = True
        else:
            raise MissingKeyError("Missing OPENAI_API_KEY")
        ws.send_json({"type": "input_audio_buffer.clear"})
        ws.send_json(build_stt_session_update(language, prompt))
        return ws, is_mock

    def stt_transcribe(self, pcm16: bytes, language: str = STT_LANGUAGE,
                       timeout: float = 20.0) -> dict:
        """Envia PCM16 24 kHz (flush en bloques de 40 ms = 1920 B) y espera
        el evento completed. Devuelve {transcript, mock, delta_recibido}."""
        ws, is_mock = self.stt_connect(language)
        try:
            chunk = int(STT_SAMPLE_RATE * 2 * STT_FLUSH_MS / 1000)  # 1920 B
            for i in range(0, len(pcm16), chunk):
                ws.send_json({"type": "input_audio_buffer.append",
                              "audio": pcm16_b64(pcm16[i:i + chunk])})
            ws.send_json({"type": "input_audio_buffer.commit"})
            deadline = time.time() + timeout
            transcript, delta = "", False
            while time.time() < deadline:
                _, payload = ws.recv(timeout=max(0.1, deadline - time.time()))
                try:
                    ev = json.loads(payload.decode("utf-8"))
                except ValueError:
                    continue
                typ = ev.get("type", "")
                if typ.endswith("input_audio_transcription.delta"):
                    delta = True
                elif typ.endswith("input_audio_transcription.completed"):
                    transcript = str(ev.get("transcript", ""))
                    return {"transcript": transcript, "mock": is_mock,
                            "delta_recibido": delta}
                elif typ == "error":
                    msg = (ev.get("error") or {}).get("message", "STT_ERROR")
                    raise RealtimeError(f"STT error del servidor: {msg}")
            raise RealtimeError("STT: timeout esperando transcription.completed")
        finally:
            ws.close()

    # -- free-voice B97 ---------------------------------------------------
    def free_voice_transcribe(self, pcm16: bytes, key: str,
                              mock_url: str | None = None) -> dict:
        """Camino B97: WSS con subprotocolos ["realtime",
        "openai-insecure-api-key.<key>"], appends en cola, commit al
        final, espera completed. Devuelve {transcript, mock,
        usage_seconds} (usage_seconds = sentSamples/24000, B98)."""
        url = mock_url or self.mock_stt_url or OPENAI_STT_URL
        ws = WSClient(url, protocols=build_free_voice_protocols(key))
        ws.connect()
        is_mock = bool(mock_url or self.mock_stt_url)
        try:
            chunk = FREE_VOICE_FLUSH_SAMPLES * 2  # 2400 muestras = 4800 B
            for i in range(0, len(pcm16), chunk):
                ws.send_json({"type": "input_audio_buffer.append",
                              "audio": pcm16_b64(pcm16[i:i + chunk])})
            ws.send_json({"type": "input_audio_buffer.commit"})
            deadline = time.time() + 20
            while time.time() < deadline:
                _, payload = ws.recv(timeout=max(0.1, deadline - time.time()))
                try:
                    ev = json.loads(payload.decode("utf-8"))
                except ValueError:
                    continue
                if ev.get("type", "").endswith(
                        "input_audio_transcription.completed"):
                    return {"transcript": str(ev.get("transcript", "")),
                            "mock": is_mock,
                            "usage_seconds": voice_turn_usage_seconds(
                                len(pcm16) // 2)}
            raise RealtimeError("free-voice: timeout esperando completed")
        finally:
            ws.close()

    # -- xAI realtime (R02) ----------------------------------------------
    def xai_connect(self, ephemeral_key: str | None = None,
                    conversation_id: str | None = None,
                    model: str = XAI_MODEL) -> tuple[WSClient, bool]:
        """Conecta a xAI. La clave efimera sale de B109 en el cliente real;
        aqui se acepta como parametro o se acuña con mint_xai_ephemeral_key
        (docs.x.ai) si hay XAI_API_KEY. La clave de cuenta NUNCA se usa
        como valor del subprotocolo (docs: la key va en Authorization
        Bearer; el subprotocolo es para la efimera)."""
        key = ephemeral_key
        if not key and not self.mock_xai_url and os.environ.get("XAI_API_KEY"):
            # v6: acuñar efímera real; si la acuñación falla, error claro
            # (antes se usaba la clave de cuenta como subprotocolo,
            # aproximación NO VERIFICADA, ahora descartada).
            key = mint_xai_ephemeral_key().get("value")
        if self.mock_xai_url:
            ws = WSClient(self.mock_xai_url,
                          protocols=build_xai_protocols(key or "mock-ephemeral"))
            ws.connect()
            return ws, True
        if not key:
            raise MissingKeyError("Missing XAI_API_KEY (o clave efimera B109)")
        url = f"{XAI_REALTIME_URL}?model={urllib.parse.quote(model)}"
        if conversation_id:
            url += f"&conversation_id={urllib.parse.quote(conversation_id)}"
        ws = WSClient(url, protocols=build_xai_protocols(key))
        ws.connect()
        return ws, False

    def xai_session_update(self, ws: WSClient, **kwargs) -> dict:
        """Envia session.update (con dedup por firma) y espera
        session.updated. Devuelve el evento session.updated."""
        update = build_xai_session_update(**kwargs)
        ws.send_json(update)
        deadline = time.time() + 15
        while time.time() < deadline:
            _, payload = ws.recv(timeout=max(0.1, deadline - time.time()))
            try:
                ev = json.loads(payload.decode("utf-8"))
            except ValueError:
                continue
            if ev.get("type") == "session.updated":
                return ev
            if ev.get("type") == "error":
                raise RealtimeError(f"xAI error: {ev.get('error')}")
        raise RealtimeError("xAI: timeout esperando session.updated")

    def xai_response_create(self, instructions: str | None = None,
                            timeout: float = 30.0, **session_kwargs) -> dict:
        """Sesion xAI completa contra real o mock: session.update,
        response.create, recoge audio (PCM 24 kHz) y transcript hasta
        response.done. Devuelve {transcript, audio_pcm, mock, events}."""
        ws, is_mock = self.xai_connect()
        try:
            self.xai_session_update(ws, instructions=instructions or "",
                                    **session_kwargs)
            create: dict = {"type": "response.create"}
            if instructions:
                create["response"] = {"instructions": instructions}
            ws.send_json(create)
            audio, transcript, events = bytearray(), "", []
            deadline = time.time() + timeout
            while time.time() < deadline:
                _, payload = ws.recv(timeout=max(0.1, deadline - time.time()))
                try:
                    ev = json.loads(payload.decode("utf-8"))
                except ValueError:
                    continue
                events.append(ev.get("type", ""))
                typ = ev.get("type", "")
                if typ in ("response.output_audio.delta", "response.audio.delta"):
                    if ev.get("delta"):
                        audio += b64_pcm16(ev["delta"])
                elif typ == "response.output_audio_transcript.done":
                    transcript = str(ev.get("transcript", ""))
                elif typ == "response.output_audio_transcript.delta":
                    transcript += str(ev.get("delta", ""))
                elif typ == "response.done":
                    return {"transcript": transcript, "audio_pcm": bytes(audio),
                            "mock": is_mock, "events": events}
                elif typ == "error":
                    raise RealtimeError(f"xAI error: {ev.get('error')}")
            raise RealtimeError("xAI: timeout esperando response.done")
        finally:
            ws.close()

    # -- Inworld TTS (R03) ------------------------------------------------
    def tts_speak(self, text: str, utterance_id: str | None = None,
                  voice_id: str | None = None, model_id: str | None = None,
                  temperature: float = TTS_TEMPERATURE_DEFAULT,
                  speaking_rate: float = TTS_SPEED_DEFAULT):
        """Generador de chunks (pcm_bytes, sample_rate_hz) del stream
        NDJSON. Sin INWORLD_API_KEY ni mock: MissingKeyError exacto del
        cliente. Sin texto: ValueError('Missing text')."""
        if not (text or "").strip():
            raise ValueError("Missing text")
        if utterance_id is not None and not str(utterance_id).strip():
            raise ValueError("Missing utteranceId")
        req = build_tts_request(text, voice_id, model_id, temperature,
                                speaking_rate)
        if os.environ.get("INWORLD_API_KEY"):
            yield from self._tts_real(req)
        elif self.mock_tts_url:
            yield from self._tts_http(self.mock_tts_url.rstrip("/")
                                      + "/tts/v1/voice:stream", req,
                                      api_key="mock")
        else:
            raise MissingKeyError("Missing INWORLD_API_KEY")

    def _tts_http(self, url: str, req: dict, api_key: str):
        parts = urllib.parse.urlparse(url)
        conn_cls = (http.client.HTTPSConnection if parts.scheme == "https"
                    else http.client.HTTPConnection)
        conn = conn_cls(parts.hostname, parts.port or
                        (443 if parts.scheme == "https" else 80), timeout=60)
        body = json.dumps(req)
        conn.request("POST", parts.path, body=body, headers={
            # main.js:38212 — Basic, NO Bearer (el contrato v8 lo tenia mal).
            "Authorization": "Basic " + api_key,
            "Content-Type": "application/json",
            "Connection": "keep-alive",
            "Content-Length": str(len(body.encode("utf-8")))})
        resp = conn.getresponse()
        if resp.status < 200 or resp.status >= 300:
            detail = resp.read().decode("utf-8", "replace")[:500]
            raise RealtimeError(
                f"Inworld TTS stream failed: {resp.status} {detail}")
        buf = b""
        while True:
            chunk = resp.read(4096)
            if not chunk:
                break
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                line = line.strip()
                if not line:
                    continue
                content = ndjson_audio_content(line.decode("utf-8", "replace"))
                if not content:
                    continue
                wav = base64.b64decode(content)
                hdr = parse_wav_header(wav)
                if not hdr:
                    continue
                pcm = wav[hdr["pcmOffset"]:hdr["pcmOffset"] + hdr["pcmBytes"]]
                if pcm:
                    yield pcm, hdr["sampleRateHz"]
        conn.close()

    def _tts_real(self, req: dict):
        yield from self._tts_http(INWORLD_TTS_URL, req,
                                  os.environ["INWORLD_API_KEY"])

    def tts_speak_collect(self, text: str, **kwargs) -> dict:
        """TTS completo: concatena chunks. Devuelve {pcm, sample_rate_hz,
        chunks, mock}."""
        chunks = list(self.tts_speak(text, **kwargs))
        rate = chunks[0][1] if chunks else TTS_SAMPLE_RATE
        return {"pcm": b"".join(p for p, _ in chunks),
                "sample_rate_hz": rate, "chunks": len(chunks),
                "mock": bool(self.mock_tts_url
                             and not os.environ.get("INWORLD_API_KEY"))}


# ------------------------------------------------------- CLI
def selftest() -> int:
    """Ronda mock completa sin claves: STT + xAI + TTS + free-voice."""
    print("selftest realtime (mocks locales, sin claves)")
    stt_srv, stt_url = start_mock_server("stt")
    xai_srv, xai_url = start_mock_server("xai")
    tts_srv, tts_url = start_mock_server("tts")
    try:
        b = RealtimeBridge(mock_stt_url=stt_url, mock_xai_url=xai_url,
                           mock_tts_url=tts_url)
        audio = sine_pcm16(440, 0.5, STT_SAMPLE_RATE)
        r = b.stt_transcribe(audio)
        print(f"  STT mock: transcript={r['transcript']!r} mock={r['mock']}")
        assert r["transcript"] == MOCK_TRANSCRIPT and r["mock"]
        r = b.xai_response_create("di hola")
        print(f"  xAI mock: transcript={r['transcript']!r} "
              f"audio={len(r['audio_pcm'])} B events={r['events']}")
        assert r["transcript"] == MOCK_XAI_TRANSCRIPT and r["mock"]
        assert len(r["audio_pcm"]) == int(0.2 * XAI_OUTPUT_RATE) * 2
        r = b.tts_speak_collect("hola mock")
        print(f"  TTS mock: {r['chunks']} chunks, {len(r['pcm'])} B PCM, "
              f"{r['sample_rate_hz']} Hz")
        assert r["chunks"] == 2 and r["sample_rate_hz"] == 48000
        r = b.free_voice_transcribe(audio, key="mock-key", mock_url=stt_url)
        print(f"  free-voice mock: transcript={r['transcript']!r} "
              f"usage_seconds={r['usage_seconds']}")
        assert r["transcript"] == MOCK_TRANSCRIPT
        assert r["usage_seconds"] == 0.5
        print("SELFTEST OK: 4/4 canales mock")
        return 0
    finally:
        stt_srv.stop()
        xai_srv.stop()
        tts_srv.shutdown()


def main() -> int:
    ap = argparse.ArgumentParser(description="Puente realtime Dexter (v3)")
    ap.add_argument("--check-keys", action="store_true",
                    help="muestra solo presencia (bool) de las claves")
    ap.add_argument("--selftest", action="store_true",
                    help="ronda mock completa sin claves")
    ap.add_argument("--serve-mock", choices=["stt", "xai", "tts", "all"],
                    help="sirve mocks locales en 127.0.0.1 hasta Ctrl-C")
    ap.add_argument("--port", type=int, default=0,
                    help="puerto base para --serve-mock (0 = efimero)")
    args = ap.parse_args()
    if args.check_keys:
        print(json.dumps(key_status(), indent=2))
        return 0
    if args.selftest:
        return selftest()
    if args.serve_mock:
        channels = ["stt", "xai", "tts"] if args.serve_mock == "all" \
            else [args.serve_mock]
        servers = []
        try:
            for ch in channels:
                srv, url = start_mock_server(ch)
                servers.append(srv)
                print(f"[mock {ch}] {url}  (MOCK LOCAL, protocolo exacto)", flush=True)
            print("Sirviendo mocks; Ctrl-C para parar.", flush=True)
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            print("parando mocks")
        finally:
            for srv in servers:
                try:
                    srv.stop()
                except Exception:
                    pass
                try:
                    srv.shutdown()
                except Exception:
                    pass
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
