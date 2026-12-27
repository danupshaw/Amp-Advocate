# Security

Report suspected vulnerabilities privately to the repository maintainer. Do not include addresses, keys, credentials, receiver serials, broker details or private backups in public issues.

Amp Advocate uses authenticated administrator-only HA WebSocket operations, exact registry identity checks, a bounded command allowlist, independent amplifier locks, scoped MQTT namespaces, typed range checks, one-use sensitive-operation confirmations bound to user, target, value, prior state and configuration revision, and sanitized diagnostic export. Backend validation is independent of frontend controls. No destructive factory-reset, firmware, or network setter is implemented. No unrestricted raw command facility is exposed.

The MQTT integration and its broker ACLs remain responsible for transport authentication and isolation. Configure a separate namespace for each amplifier and protect the HA administrator account. Local backup files contain private mappings. The optional underlying integration may report optimistic state; this is not equivalent to physical hardware acceptance.

Security review and real HA permission tests remain release gates; this candidate is not a certified secure release.
