"""Transport-neutral capability descriptions and fail-closed validation."""
from dataclasses import dataclass, asdict, field
import math
import re

PAGES = ("Overview", "Sound", "Equalization", "Speakers", "Zones", "Video", "Remote", "Automation", "Display", "Amplifier settings")
UNKNOWN = (None, "unknown", "unavailable")
RISKS = {"routine", "sensitive", "destructive"}
class Invalid(ValueError):
    """User-facing validation error without private internals."""

@dataclass
class Capability:
    id: str
    label: str
    pages: list[str]
    kind: str = "readout"
    value: object = None
    readable: bool = True
    writable: bool = False
    status: str = "unknown"
    evidence: str = "registry"
    transport: str = "HA entity"
    options: list = field(default_factory=list)
    minimum: float | None = None
    maximum: float | None = None
    step: float | None = None
    unit: str = ""
    risk: str = "routine"
    consequence: str = ""
    verification: str = "not tested"
    zone: str = "Main"
    group: str = ""
    semantic: str = ""
    detail: str = ""
    hardware_capability: str = ""
    applicability: str = ""
    availability: str = ""
    def public(self):
        return asdict(self)
    def validate(self, value):
        if not self.writable or self.status != "available":
            raise Invalid("Control is not currently available.")
        if self.risk == "destructive":
            raise Invalid("Destructive operations are not exposed.")
        if self.kind == "toggle":
            if type(value) is not bool:
                raise Invalid("Choose On or Off.")
        elif self.kind == "select":
            if type(value) is not str or value not in self.options:
                raise Invalid("Choose an available option.")
        elif self.kind == "number":
            if type(value) not in (float, int) or not math.isfinite(value):
                raise Invalid("Enter a finite number.")
            if self.minimum is None or self.maximum is None or not self.minimum <= value <= self.maximum:
                raise Invalid("Value outside permitted range.")
            if self.step and not math.isclose((value-self.minimum)/self.step, round((value-self.minimum)/self.step), abs_tol=1e-6):
                raise Invalid("Value does not match the permitted increment.")
        elif self.kind == "button":
            if value is not True:
                raise Invalid("Invalid action.")
        else:
            raise Invalid("Read-only capability.")
        return value

def same(a, b, step=None):
    if type(a) in (float,int) and type(b) in (float,int):
        return math.isclose(a,b,rel_tol=0,abs_tol=max(1e-6,(step or 0)/10))
    return type(a) is type(b) and a == b

def text_value(value, limit=120):
    if not isinstance(value,str) or not value.strip() or len(value)>limit or re.search(r"[\x00-\x1f\x7f]",value):
        raise Invalid("Invalid text field.")
    return value.strip()

def available_pages(capabilities):
    return [p for p in PAGES if p in ("Overview","Amplifier settings") or any(p in c.pages for c in capabilities)]


def migrate_page(page):
    return {"Inputs":"Overview","Sources":"Overview","Diagnostics":"Amplifier settings"}.get(page,page)
