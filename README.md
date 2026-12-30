# Amp Advocate

<img src="custom_components/amp_advocate/brand/icon.png" width="128" alt="Amp Advocate fox">

**Your amplifier control center.**

Amp Advocate is a local Home Assistant custom integration for managing individual amplifiers and AV receivers through one capability-aware application. It is not a media player replacement or a whole-home music controller.

## v0.4.1 — Supplemental sound reliability

- Existing profiles and media player associations are preserved; no new setup is required. Upgrade through the existing custom Marketplace repository, then restart Home Assistant when convenient.
- Confirmed On uses green; Off and Standby retain faded orange. Playback and pending styles remain unchanged.
- Context-dependent Sound controls retain supported capability evidence during retrieval and temporary failures. Confirmed mode, source, audio format and connection changes schedule bounded read-only queries on the existing TheFab21 receiver connection.
- Auro-Matic Preset and Strength are distinct from native AURO-3D Mode. Controls remain disabled until current values and writable options or bounds are verified. Advanced Diagnostics explains support, applicability, current availability and query outcomes.
- All artwork, amplifier and secondary-player controls, speaker pages, and configuration behavior from v0.4.0 are retained.

Regular numbered owner-testing release via the custom repository link. No public catalog submission. Live receiver responses and setters remain unverified; inspect Advanced Diagnostics in an appropriate listening context before testing hardware commands.

See [v0.4.1 verification and device test plan](docs/v0.4.1-verification.md). Rendered mock evidence: [retrieving on mobile](docs/screenshots/v0.4.1/chromium-mobile-sound-retrieving.jpg), [temporarily unavailable on desktop](docs/screenshots/v0.4.1/webkit-desktop-sound-unavailable.jpg), [verified controls on mobile](docs/screenshots/v0.4.1/webkit-mobile-sound-verified.jpg).

## v0.4.0 — Media artwork, interaction reliability and compact controls

- Independent secondary-player presentation: off and unavailable players no longer borrow amplifier source information, display stale tracks or advertise unknown volume.
- Home Assistant local artwork proxy first, validated public HTTPS fallback, bounded retries, track/cache-aware image lifecycle and shared compact/expanded artwork. No backend URL fetching or persisted proxy credentials.
- Dedicated centered pending indicator, stable through snapshot reconciliation; no duplicate pending notification; reported state remains authoritative.
- Background refresh failures retry with bounded backoff; partial snapshot failures retain other device state and expose scoped diagnostic details. Routine refreshes do not display a persistent generic failure banner.
- Compact artwork fills the card interior; content-sized centered Save/Discard buttons and layout-independent save notification; corrected Denon directional pad and neutral Enter.
- Preserves previously configured amplifiers, mappings, volume safety limits and secondary player associations. HDMI output and Quick Select remain subject to verified receiver responses, advertisement and safety limits.

Regular numbered owner-testing release via the repository link. Not a public Marketplace catalog submission. Automated tests and rendered mock verification are release gates; live hardware writes and physical iOS companion-app validation remain separate.

See [v0.4.0 verification and device test plan](docs/v0.4.0-verification.md).

## Features

- Separate amplifier selection and per-amplifier pages, with saved navigation and responsive light/dark appearance.
- Denon and Marantz discovery via the existing [TheFab21 integration](https://github.com/TheFab21/ha-denon-marantz-avr); no duplicate media players or Telnet connections.
- Explicit enrollment of MQTT-discovered devices and declarative plain-text/JSON topic profiles using Home Assistant MQTT.
- Entity-backed controls, contextual capability detection, bounded supplemental receiver queries, state readback and sensitive-operation confirmations.
- Local configuration backups, portable schema export and guided rebinding, and sanitized diagnostic exports.
- Advanced HDMI setup, graphic equalizer and configured speaker calibration (device-reported options and safeguards).

The [capability matrix](docs/capabilities.md) differentiates implemented, conditional, read-only and outstanding capabilities. A reported capability is not a guarantee that a particular model supports writing it.

## Installation

Requires Home Assistant 2025.12 or newer. Administrator access is required.

1. Open **Settings → Marketplace → Add from link** (or HACS → Custom repositories).
2. Add `https://github.com/danupshaw/Amp-Advocate` with type **Integration**.
3. Open Amp Advocate and download the regular release **v0.4.1**.
4. Restart Home Assistant, then add Amp Advocate under **Settings → Devices & services → Add integration**.
5. Open its sidebar panel and use **Settings → Amplifier Manager** to explicitly enroll a compatible device. No amplifier is energized during startup or discovery.

For manual installation, extract the integration ZIP from the GitHub release into the Home Assistant configuration directory (it contains `custom_components/amp_advocate`), then continue at step 4.

For Denon/Marantz, install and configure TheFab21 separately first. The supplemental shared receiver bridge targets its reviewed 1.12.0 runtime contract; other versions fall back to entity-backed controls. MQTT-only installations do not require TheFab21. For raw topic profiles, configure HA MQTT before adding a profile.

Use the tagged release, not a branch or commit, for normal Marketplace updates. The owner-testing release is installable but live hardware and installed-version verification remain open.

## Upgrade from v0.3.0

Install the regular v0.4.1 release from the existing custom Marketplace repository, then restart Home Assistant. Existing profiles, device associations, secondary players and explicitly configured volume limits remain unchanged. No migration or hardware commands are required.

## Upgrade from v0.2.0

Back up local configuration, install the numbered update and restart Home Assistant. Existing amplifier profiles, exact media-player associations, limits and preferences are retained. The old paired-player selector has moved into Settings → the selected amplifier → Secondary media player. Select None to remove the card; choose a specific integration entity to change it. Save normally. Appearance is Classic by default; choose an artwork style per amplifier. No device commands are sent on upgrade.

## Upgrade from v0.1.0

Back up local settings before updating. Select the numbered update in Marketplace, install it, and restart Home Assistant when prompted. Existing bindings and explicit volume ceilings are preserved; legacy Inputs/Sources preferences map to Overview and Diagnostics maps to Amplifier settings. A recognized MC331 with an empty mapping receives its firmware-backed controls on startup. If a manually mapped device already has controls, its entry is preserved. A legacy 65% value may be intentional, so review it in Settings instead of silently replacing it. Pairing defaults to None.

## Rendered screenshots (v0.4.0)

Actual browser-rendered panel using fictional devices. The [verification report](docs/v0.4.0-verification.md) records geometry, test runs and animation evidence.

| Desktop · light | Mobile · dark |
|---|---|
| [Integrated Overview](docs/screenshots/v0.4.0/desktop.jpg) | [Compact player](docs/screenshots/v0.4.0/mobile-secondary.jpg) · [Expanded popup](docs/screenshots/v0.4.0/mobile-popup.jpg) |
| [Measured toolbar geometry](docs/screenshots/v0.4.0/desktop-geometry.json) | [Remote](docs/screenshots/v0.4.0/mobile-remote.jpg) · [Save toolbar](docs/screenshots/v0.4.0/mobile-settings.jpg) |
| [Rendered verification artifact](https://github.com/danupshaw/Amp-Advocate/actions/runs/52169354750) | [WebKit animation measurements](docs/screenshots/v0.4.0/webkit-mobile-evidence.json) |

## Previous rendered screenshots (v0.3.0)

Actual v0.3.0 Chromium captures from the packaged panel with fictional profiles, not live hardware:

| Desktop · light | Mobile · dark |
|---|---|
| [Integrated Overview](docs/screenshots/v0.3.0/desktop.jpg) | [Integrated Overview](docs/screenshots/v0.3.0/mobile.jpg) |
| [Crescendo component comparison](docs/screenshots/v0.3.0/desktop-crescendo-comparison.jpg) | [Crescendo component comparison](docs/screenshots/v0.3.0/mobile-crescendo-comparison.jpg) |
| [Full desktop and mobile test artifact](https://github.com/danupshaw/Amp-Advocate/actions/runs/52160343710) | [Secondary card](docs/screenshots/v0.3.0/mobile-secondary.jpg) · [Expanded player](docs/screenshots/v0.3.0/mobile-popup.jpg) · [Settings toolbar](docs/screenshots/v0.3.0/mobile-settings.jpg) |

## Documentation

- [Capability matrix](docs/capabilities.md)
- [MQTT profiles](docs/mqtt-profiles.md)
- [Adapter development](docs/adapters.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Security](SECURITY.md)
- [v0.4.0 verification](docs/v0.4.0-verification.md)
- [v0.3.0 design and verification](docs/v0.3.0-verification.md)
- [Previous release readiness](docs/release-readiness-v0.2.0.md)
- [MC331 profile and future firmware metadata](docs/amplifier-profiles.md)
- [AURO, HDMI and verification evidence](docs/v0.2.0-verification.md)
- [Tooltip coverage](docs/tooltip-audit.md)
- [Changelog](CHANGELOG.md)
- [Development roadmap](ROADMAP.md)

## Credits and license

MIT. Thanks to TheFab21, the denonavr maintainers, LaserGuruGuy's protocol research, Crescendo's visual design, Lucide and the Playwrite font project. See [third-party notices](NOTICE.md). Amp Advocate is an independent project, not endorsed by amplifier manufacturers or Home Assistant.
