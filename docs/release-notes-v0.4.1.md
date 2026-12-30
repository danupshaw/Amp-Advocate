## v0.4.1 — Supplemental sound reliability

- Existing profiles and media player associations are preserved; no new setup is required. Upgrade through the existing custom Marketplace repository, then restart Home Assistant when convenient.
- Confirmed On uses green; Off and Standby retain faded orange. Playback and pending styles remain unchanged.
- Context-dependent Sound controls retain supported capability evidence during retrieval and temporary failures. Confirmed mode, source, audio format and connection changes schedule bounded read-only queries on the existing TheFab21 receiver connection.
- Auro-Matic Preset and Strength are distinct from native AURO-3D Mode. Controls remain disabled until current values and writable options or bounds are verified. Advanced Diagnostics explains support, applicability, current availability and query outcomes.
- All artwork, amplifier and secondary-player controls, speaker pages, and configuration behavior from v0.4.0 are retained.

Regular numbered owner-testing release via the custom repository link. No public catalog submission. Live receiver responses and setters remain unverified; inspect Advanced Diagnostics in an appropriate listening context before testing hardware commands.
