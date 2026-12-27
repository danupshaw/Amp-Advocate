## v0.4.0 — Media artwork, interaction reliability and compact controls

- Independent secondary-player presentation: off and unavailable players no longer borrow amplifier source information, display stale tracks or advertise unknown volume.
- Home Assistant local artwork proxy first, validated public HTTPS fallback, bounded retries, track/cache-aware image lifecycle and shared compact/expanded artwork. No backend URL fetching or persisted proxy credentials.
- Dedicated centered pending indicator, stable through snapshot reconciliation; no duplicate pending notification; reported state remains authoritative.
- Background refresh failures retry with bounded backoff; partial snapshot failures retain other device state and expose scoped diagnostic details. Routine refreshes do not display a persistent generic failure banner.
- Compact artwork fills the card interior; content-sized centered Save/Discard buttons and layout-independent save notification; corrected Denon directional pad and neutral Enter.
- Preserves previously configured amplifiers, mappings, volume safety limits and secondary player associations. HDMI output and Quick Select remain subject to verified receiver responses, advertisement and safety limits.

Regular numbered owner-testing release via the repository link. Not a public Marketplace catalog submission. Automated tests and rendered mock verification are release gates; live hardware writes and physical iOS companion-app validation remain separate.
