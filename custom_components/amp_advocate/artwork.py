"""Client-only artwork candidates. Never fetch URLs on the server or persist tokens."""
import hashlib
import json
import re
import ipaddress
from urllib.parse import urlsplit

_PROXY = re.compile(r"^/api/media_player_proxy/media_player\.[a-zA-Z0-9_]+$")

def safe_artwork(value):
    if not isinstance(value, str) or not value or len(value)>8192 or re.search(r"[\x00-\x20\x7f\\]",value):
        return None
    try:
        parts=urlsplit(value)
        if not parts.scheme and not parts.netloc:
            return value if _PROXY.fullmatch(parts.path) and not parts.fragment else None
        if parts.scheme!="https" or not parts.hostname or parts.username or parts.password or parts.fragment:
            return None
        if parts.path.startswith("/api/media_player_proxy/"): # never send HA credentials to another origin
            return None
        host=parts.hostname.lower().rstrip(".")
        if "." not in host or host.endswith((".local",".localhost",".internal",".lan",".home")):
            return None
        try:
            if not ipaddress.ip_address(host).is_global:return None
        except ValueError:
            if not re.fullmatch(r"[a-z0-9.-]+",host) or all(re.fullmatch(r"(?:0x[0-9a-f]+|[0-9]+)",part) for part in host.split(".")):return None
        _=parts.port
        return value
    except (ValueError,UnicodeError):
        return None

def artwork_sources(attributes):
    return list(dict.fromkeys(v for key in ("entity_picture_local","entity_picture") if (v:=safe_artwork(attributes.get(key)))))

def artwork_key(entity,attributes,sources):
    # Transient fingerprint only; track and token/cache changes invalidate old art.
    fields=[entity,*[attributes.get(k) for k in ("media_content_id","media_title","media_artist","media_album_name","source")],sources]
    return hashlib.sha256(json.dumps(fields,default=str,ensure_ascii=True).encode()).hexdigest()[:24]
