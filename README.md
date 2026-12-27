# Amp Advocate

<img src="custom_components/amp_advocate/brand/icon.png" width="128" alt="Amp Advocate fox">

**Your amplifier control center.**

Amp Advocate is a local Home Assistant custom integration for managing individual amplifiers and AV receivers through one capability-aware application. It is not a media player replacement or a whole-home music controller.

## v0.2.0 — Amplifier interoperability and usability

- Expanded, capability-driven Overview with optional, independent Home Assistant media-player pairing; source selection appears on Overview and Remote.
- Confirmed/potential/advanced discovery, automatic MC331 controller mapping, operation, automation and display sections, and separate feedback mapping.
- Remote reorganized around receiver zones, navigation, source, bounded volume, sound categories, HDMI output and guarded Quick Select recall.
- Auro-Matic preset, strength and native AURO-3D mode are distinct conditional receiver controls. Strength uses the advertised 0–15 range, not the older library validator.
- Advanced Diagnostics consolidates evidence, missing optional responses and refresh controls; settings, accessible help, stable interaction, scroll and save feedback have been revised.
- New application volume limits use a reported hardware limit when available, otherwise 100%; existing limits are preserved. No change to hardware volume or amplifier configuration is made on enrollment or upgrade.

This regular numbered release is intended for owner testing via a custom Marketplace repository link, not submission to the public Marketplace catalog. Live write verification has not been performed. Review the capability matrix and release-readiness guide before using hardware controls.

See [release readiness](docs/release-readiness-v0.2.0.md) and the [v0.2.0 verification guide](docs/v0.2.0-verification.md).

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
3. Open Amp Advocate and download the regular release **v0.2.0**.
4. Restart Home Assistant, then add Amp Advocate under **Settings → Devices & services → Add integration**.
5. Open its sidebar panel and use **Settings → Amplifier Manager** to explicitly enroll a compatible device. No amplifier is energized during startup or discovery.

For manual installation, extract the integration ZIP from the GitHub release into the Home Assistant configuration directory (it contains `custom_components/amp_advocate`), then continue at step 4.

For Denon/Marantz, install and configure TheFab21 separately first. The supplemental shared receiver bridge targets its reviewed 1.12.0 runtime contract; other versions fall back to entity-backed controls. MQTT-only installations do not require TheFab21. For raw topic profiles, configure HA MQTT before adding a profile.

Use the tagged release, not a branch or commit, for normal Marketplace updates. The owner-testing release is installable but live hardware and installed-version verification remain open.

## Upgrade from v0.1.0

Back up local settings before updating. Select the numbered update in Marketplace, install it, and restart Home Assistant when prompted. Existing bindings and explicit volume ceilings are preserved; legacy Inputs/Sources preferences map to Overview and Diagnostics maps to Amplifier settings. A recognized MC331 with an empty mapping receives its firmware-backed controls on startup. If a manually mapped device already has controls, its entry is preserved. A legacy 65% value may be intentional, so review it in Settings instead of silently replacing it. Pairing defaults to None.

## Screenshots

Actual v0.2.0 browser verification captures from the packaged panel with fictional profiles (not live hardware):

| Desktop · light | Mobile · dark |
|---|---|
| [Overview](docs/screenshots/v0.2.0/desktop.jpg) | [Overview](docs/screenshots/v0.2.0/mobile.jpg) |
| [Graphic EQ](docs/screenshots/v0.2.0/desktop-eq.jpg) | [Graphic EQ](docs/screenshots/v0.2.0/mobile-eq.jpg) |
| [MQTT profile editor](docs/screenshots/v0.2.0/desktop-settings.jpg) | [MQTT profile editor](docs/screenshots/v0.2.0/mobile-settings.jpg) |

## Documentation

- [Capability matrix](docs/capabilities.md)
- [MQTT profiles](docs/mqtt-profiles.md)
- [Adapter development](docs/adapters.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Security](SECURITY.md)
- [Release readiness](docs/release-readiness-v0.2.0.md)
- [MC331 profile and future firmware metadata](docs/amplifier-profiles.md)
- [AURO, HDMI and verification evidence](docs/v0.2.0-verification.md)
- [Tooltip coverage](docs/tooltip-audit.md)
- [Changelog](CHANGELOG.md)
- [Development roadmap](ROADMAP.md)

## Credits and license

MIT. Thanks to TheFab21, the denonavr maintainers, LaserGuruGuy's protocol research, Crescendo's visual design, Lucide and the Playwrite font project. See [third-party notices](NOTICE.md). Amp Advocate is an independent project, not endorsed by amplifier manufacturers or Home Assistant.
