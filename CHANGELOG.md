# Changelog

## v0.4.1 — Supplemental sound reliability

- Existing profiles and media player associations are preserved; no new setup is required. Upgrade through the existing custom Marketplace repository, then restart Home Assistant when convenient.
- Confirmed On uses green; Off and Standby retain faded orange. Playback and pending styles remain unchanged.
- Context-dependent Sound controls retain supported capability evidence during retrieval and temporary failures. Confirmed mode, source, audio format and connection changes schedule bounded read-only queries on the existing TheFab21 receiver connection.
- Auro-Matic Preset and Strength are distinct from native AURO-3D Mode. Controls remain disabled until current values and writable options or bounds are verified. Advanced Diagnostics explains support, applicability, current availability and query outcomes.
- All artwork, amplifier and secondary-player controls, speaker pages, and configuration behavior from v0.4.0 are retained.

Regular numbered owner-testing release via the custom repository link. No public catalog submission. Live receiver responses and setters remain unverified; inspect Advanced Diagnostics in an appropriate listening context before testing hardware commands.

# Amp Advocate release history

## v0.3.0 — Integrated amplifier and media controls

- Crescendo-derived expanded amplifier card, compact secondary player and expanded secondary-player dialog, with standalone media controls, artwork appearances, volume and mute controls, and supported playback functions.
- Secondary media player selection moved to the amplifier editor in Settings. Existing associations remain intact; selections identify the exact integration entity, with explicit group and alternative-integration labels.
- Immediate control-specific pending feedback and distinct reported, dispatched, failed and unverified outcomes. Longer MC331 startup verification waits for actual feedback, not elapsed time.
- Floating save feedback no longer changes toolbar dimensions; compact safe-area-aware Save/Discard toolbar; ordinary help icons removed.
- Existing receiver, speaker, equalization, remote, discovery, MQTT, configuration and diagnostic features retained.

This regular numbered release is for owner testing through the custom repository link, not submission to the public Marketplace catalog. Live hardware writes and installation on a physical Home Assistant instance require separate verification. See the v0.3.0 verification guide before testing hardware.

## v0.2.0 — Amplifier interoperability and usability

- Expanded, capability-driven Overview with optional, independent Home Assistant media-player pairing; source selection appears on Overview and Remote.
- Confirmed/potential/advanced discovery, automatic MC331 controller mapping, operation, automation and display sections, and separate feedback mapping.
- Remote reorganized around receiver zones, navigation, source, bounded volume, sound categories, HDMI output and guarded Quick Select recall.
- Auro-Matic preset, strength and native AURO-3D mode are distinct conditional receiver controls. Strength uses the advertised 0–15 range, not the older library validator.
- Advanced Diagnostics consolidates evidence, missing optional responses and refresh controls; settings, accessible help, stable interaction, scroll and save feedback have been revised.
- New application volume limits use a reported hardware limit when available, otherwise 100%; existing limits are preserved. No change to hardware volume or amplifier configuration is made on enrollment or upgrade.

This regular numbered release is intended for owner testing via a custom Marketplace repository link, not submission to the public Marketplace catalog. Live write verification has not been performed. Review the capability matrix and release-readiness guide before using hardware controls.



## v0.4.0 — Media artwork, interaction reliability and compact controls

- Independent secondary-player presentation: off and unavailable players no longer borrow amplifier source information, display stale tracks or advertise unknown volume.
- Home Assistant local artwork proxy first, validated public HTTPS fallback, bounded retries, track/cache-aware image lifecycle and shared compact/expanded artwork. No backend URL fetching or persisted proxy credentials.
- Dedicated centered pending indicator, stable through snapshot reconciliation; no duplicate pending notification; reported state remains authoritative.
- Background refresh failures retry with bounded backoff; partial snapshot failures retain other device state and expose scoped diagnostic details. Routine refreshes do not display a persistent generic failure banner.
- Compact artwork fills the card interior; content-sized centered Save/Discard buttons and layout-independent save notification; corrected Denon directional pad and neutral Enter.
- Preserves previously configured amplifiers, mappings, volume safety limits and secondary player associations. HDMI output and Quick Select remain subject to verified receiver responses, advertisement and safety limits.

Regular numbered owner-testing release via the repository link. Not a public Marketplace catalog submission. Automated tests and rendered mock verification are release gates; live hardware writes and physical iOS companion-app validation remain separate.


## 0.1.0 — 2026-12-27 (owner testing)

- Multi-amplifier integration and panel; Denon/Marantz via TheFab21 and custom MQTT entity/topic adapters.
- Capability-driven controls and pages, receiver discovery, bounded protocol and state verification, scoped safety confirmations.
- Crescendo-derived design assets, original Amp Advocate mascot, responsive theme and navigation.
- Configuration management and diagnostic exports; offline regression tests.
- Approved light/dark branding, guided MQTT profile editor and portable rebinding, bounded setup API for HDMI and EQ, configured-speaker calibration, refreshed browser and HA verification.
- 46 offline tests and both Home Assistant lifecycle/browser checks passed. Live equipment readback and installed Marketplace verification remain pending. See release readiness.
