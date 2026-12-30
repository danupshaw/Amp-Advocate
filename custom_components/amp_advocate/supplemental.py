"""Context-scoped supplemental sound reports. Hardware evidence outlives values.

No transport here; the adapter serializes allowlisted reads on its existing bridge.
A generation is local correlation, not a Denon wire transaction identifier.
"""
from dataclasses import dataclass, field
from collections import deque
import re
import time
from . import protocol

SOUND = tuple(s for s in protocol.SPECS if s.page == "Sound")
KEYS = {s.key for s in SOUND}
AURO = {"auro_preset", "auro_strength", "auro_mode"}
FRESH = 120
RENEW = 110
DEBOUNCE = 1.0
RETRIES = (3, 10)  # Three attempts per generation; no endless optional polling.
UNKNOWN_TEXT = {"", "UNKNOWN", "UNAVAILABLE", "NONE", "NO SIGNAL", "---", "-"}

def normalized(value):
    if not isinstance(value, str):
        return None
    v = re.sub(r"[^A-Z0-9]+", " ", value.upper()).strip()
    return None if v in UNKNOWN_TEXT else v

def mode_name(value):
    v = normalized(value)
    if v in ("AURO3D", "AURO 3D"): return "AURO 3D"
    if v in ("AURO2DSURR", "AURO 2D SURROUND", "AURO SURROUND"): return "AURO SURROUND"
    if v in ("DSUR", "DOLBY AUDIO DSUR", "DOLBY SURROUND"): return "DOLBY SURROUND"
    return v

def documented(model, key):
    # Exact model-specific manual (not a blanket model-family assumption).
    return key in AURO and normalized(model) in ("AVR X3900H", "DENON AVR X3900H", "AVC X3900H", "DENON AVC X3900H")

@dataclass(frozen=True)
class Context:
    power: str
    source: str | None
    mode: str | None
    signal: str | None
    channels: str | None
    preset: str | None
    connected: bool

def applicability(s, ctx, model=""):
    """True / False / None (insufficient context), plus a concise explanation."""
    if ctx is None or ctx.power == "unknown": return None, "Receiver power/context unknown"
    if ctx.power != "on": return False, "Receiver inactive"
    mode, signal = ctx.mode, ctx.signal
    if not mode: return None, "Confirmed sound mode unavailable"
    if s.key in AURO:
        if mode not in ("AURO 3D", "AURO SURROUND"): return False, "Requires AURO listening mode"
        if s.key == "auro_mode" and mode != "AURO 3D": return False, "Native decoding requires AURO-3D"
        if not signal: return None, "Incoming audio format unavailable"
        native = "AURO" in signal
        if s.key == "auro_mode":
            return (True, "Native AURO-3D signal") if native else (False, "Requires native AURO-3D signal")
        # Do not assume an AURO-encoded stream lacks height channels. The input
        # channel report does not reliably establish native height encoding.
        return (False, "Native AURO height channels reported") if native and ctx.channels and any(x in ctx.channels.split() for x in ("FHL","FHR","SHL","SHR","TFL","TFR","TML","TMR","TBL","TBR","VOG","CH")) else (None, "Native AURO height content cannot be ruled out") if native else (True, "Auro-Matic upmixing of non-native signal")
    if documented(model, "auro_preset"):
        if s.key == "center_spread": return mode == "DOLBY SURROUND", "Requires Dolby Surround"
        if s.key == "neural": return mode in ("DTS X", "DTS X MSTR"), "Requires DTS:X decoding"
        if s.key == "virtualizer":
            ok = mode == "DOLBY ATMOS" or "DOLBY SURROUND" in mode
            return ok, "Requires Dolby Atmos/Surround; receiver also determines speaker-layout eligibility"
        if s.key == "cinema_eq" and (mode in ("DIRECT","PURE DIRECT","STEREO","ORIGINAL SOUND MODE") or mode in ("MONO MOVIE","ROCK ARENA","JAZZ CLUB","VIDEO GAME","MATRIX","VIRTUAL","MULTI CH STEREO")):
            return False, "Not available in direct, stereo or original modes"
        if s.key in ("loudness", "drc", "dialogue", "lfe"):
            if not signal: return None, "Incoming audio format unavailable"
            dolby = any(v in signal for v in ("DOLBY DIGITAL", "DOLBY TRUEHD", "DOLBY ATMOS", "DD PLUS", "DOLBY AUDIO", "DOLBY D"))
            if s.key == "loudness": return dolby, "Requires supported Dolby input"
            if s.key == "drc": return dolby or "DTS" in signal, "Requires supported Dolby/DTS input"
            if s.key == "dialogue": return "DTS X" in signal, "Requires dialogue-control-compatible DTS:X input"
            if s.key == "lfe":
                if not ctx.channels: return None, "Input channels unavailable"
                return "LFE" in ctx.channels and (dolby or "DTS" in signal or "DVD AUDIO" in signal), "Requires LFE in compatible input"
    if s.context and not any(v in mode for v in s.context):
        return False, "Not applicable in confirmed sound mode"
    return True, "Current mode passes documented gate; receiver response required"

@dataclass
class Report:
    value: object = None
    at: float | None = None
    generation: int = -1
    last_verified: object = None
    last_success: float | None = None
    last_query: float | None = None
    attempts: int = 0
    due: float = 0
    phase: str = "unverified"
    reason: str = "No current report"
    evidence: bool = False
    events: deque = field(default_factory=lambda: deque(maxlen=8))

class SupplementalSound:
    def __init__(self):
        self.context = None
        self.generation = 0
        self.settle_at = 0
        self.records = {s.key: Report() for s in SOUND}
        self.invalidation = "Initial context"

    def note(self, key, result, reason=""):
        r = self.records[key]
        r.events.append({"timestamp": time.time(), "generation": self.generation, "result": result, "reason": reason})

    def observe(self, ctx, now):
        if ctx == self.context: return False
        old = self.context
        fields = ("power", "source", "mode", "signal", "channels", "preset", "connected")
        self.invalidation = "Initial context" if old is None else "Changed: " + ", ".join(k for k in fields if getattr(old,k)!=getattr(ctx,k))
        self.context = ctx
        self.generation += 1
        self.settle_at = now + DEBOUNCE
        for key, r in self.records.items():
            r.value = r.at = None
            r.generation = -1
            r.attempts = 0
            r.due = self.settle_at
            r.phase = "unverified"
            r.reason = self.invalidation
            self.note(key, "invalidated", self.invalidation)
        return True

    def evidence(self, s, advertisement, model):
        if s.xml in advertisement: return "Receiver Deviceinfo advertisement"
        if self.records[s.key].evidence: return "Parsed receiver response"
        if documented(model, s.key): return "Model-specific X3900H documentation"
        return None

    def due(self, s, now):
        r = self.records[s.key]
        return now >= self.settle_at and now >= r.due and r.phase != "retrieving"

    def sent(self, key):
        r = self.records[key]
        r.phase = "retrieving"
        r.last_query = time.time()
        r.attempts += 1
        r.reason = "Awaiting current-context report"
        self.note(key, "sent")

    def answered(self, key, value, generation, now):
        r = self.records[key]
        if generation != self.generation:
            self.note(key, "rejected", "Obsolete context generation")
            return False
        r.evidence = True
        r.value = r.last_verified = value
        r.at = now
        r.last_success = time.time()
        r.generation = generation
        r.attempts = 0
        r.due = now + RENEW
        r.phase = "verified"
        r.reason = "Matching parsed report in current query window"
        self.note(key, "answered")
        return True

    def failed(self, key, generation, reason, now):
        if generation != self.generation:
            self.note(key, "rejected", "Obsolete query")
            return
        r = self.records[key]
        r.phase = "temporarily unavailable" if reason == "timeout" else "communication failure"
        r.reason = reason
        r.due = now + RETRIES[r.attempts-1] if 0 < r.attempts <= len(RETRIES) else float("inf")
        self.note(key, "timed out" if reason == "timeout" else "failed", reason)

    def report(self, s, advertisement, model, now):
        r = self.records[s.key]
        support = self.evidence(s, advertisement, model)
        applies, why = applicability(s, self.context, model)
        connected = bool(self.context and self.context.connected)
        fresh = r.generation == self.generation and r.at is not None and now-r.at < FRESH
        availability = r.phase
        if not connected: availability = "communication failure"
        elif r.phase == "verified" and not fresh: availability = "stale"
        elif r.phase == "unverified" and support and applies is True and r.due != float("inf"): availability = "retrieving"
        visible = bool(support and applies is not False)
        # On unknown context, hide unrelated candidates rather than expose all
        # parameters; already relevant AURO mode with missing signal remains visible.
        if applies is None and not (self.context and self.context.power == "on" and self.context.mode):
            visible = False
        value = r.value if fresh and availability in ("verified","retrieving") and applies is True else None
        c = protocol.describe(s,value,advertisement,self.context.mode or "" if self.context else "",fresh and value is not None,connected)
        c.writable = bool(c.writable and applies is True and availability == "verified" and (c.kind != "select" or value in c.options))
        c.status = "available" if value is not None and connected and availability == "verified" else availability
        if c.status == "verified": c.status = "unverified"
        c.evidence = support or "Research candidate"
        c.verification = "current contextual receiver report" if availability == "verified" and value is not None else "current value not verified"
        c.detail = why if applies is not True else r.reason
        c.hardware_capability = "supported" if support else "unknown"
        c.applicability = "applicable" if applies is True else "not applicable" if applies is False else "unknown"
        c.availability = availability
        diagnostic = {"key":s.key,"label":s.label,"page":s.page,"hardware_capability":c.hardware_capability,
                      "evidence":c.evidence,"applicability":c.applicability,"applicability_reason":why,
                      "availability":availability,"last_verified_value":r.last_verified,"last_success":r.last_success,
                      "last_query":r.last_query,"query":s.query,"query_result":r.phase,"failure_reason":r.reason,
                      "context_generation":self.generation,"invalidation":self.invalidation,
                      "retry":"waiting for context/manual refresh" if r.due==float("inf") else "scheduled" if applies is True and connected and support else "skipped",
                      "attempts":r.attempts,"visible":visible,"writable":c.writable,"events":list(r.events)}
        return c, diagnostic
