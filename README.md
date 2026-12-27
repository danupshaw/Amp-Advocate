# Amp Advocate

<img src="custom_components/amp_advocate/brand/icon.png" width="128" alt="Amp Advocate fox">

**Your amplifier control center.**

Amp Advocate is a local Home Assistant custom integration for managing individual amplifiers and AV receivers through one capability-aware application. It is not a media player replacement or a whole-home music controller.

## v0.1.0 — Initial owner-testing release

Install from the custom repository in Marketplace, then restart Home Assistant and add the Amp Advocate integration. No automatic amplifier commands are sent during startup or discovery.

- Multi-amplifier control center for TheFab21 Denon/Marantz receivers and custom MQTT amplifier profiles.
- Capability-aware controls, per-amplifier pages, approved light/dark branding and responsive navigation.
- Explicit device enrollment, scoped command validation, sensitive-operation confirmations, portable profiles and diagnostics.
- Automated regression, browser and Home Assistant lifecycle tests passed; actual receiver and MQTT hardware readback remains pending. Unverified or inaccessible capabilities are identified in the capability matrix. Do not use advanced hardware configuration before reviewing the release-readiness guide.

This is a regular numbered release for owner testing through a custom repository URL, not a public Marketplace catalog submission. Live hardware validation is not yet complete.

See [release readiness](docs/release-readiness.md) before installing or controlling real equipment.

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

1. Open Marketplace / HACS, then open **Custom repositories**.
2. Add `https://github.com/danupshaw/Amp-Advocate` with type **Integration**.
3. Open Amp Advocate and download the regular release **v0.1.0**.
4. Restart Home Assistant, then add Amp Advocate under **Settings → Devices & services → Add integration**.
5. Open its sidebar panel and use **Settings → Amplifier Manager** to explicitly enroll a compatible device. No amplifier is energized during startup or discovery.

For manual installation, extract the integration ZIP from the GitHub release into the Home Assistant configuration directory (it contains `custom_components/amp_advocate`), then continue at step 4.

For Denon/Marantz, install and configure TheFab21 separately first. The supplemental shared receiver bridge targets its reviewed 1.12.0 runtime contract; other versions fall back to entity-backed controls. MQTT-only installations do not require TheFab21. For raw topic profiles, configure HA MQTT before adding a profile.

Use the tagged release, not a branch or commit, for normal Marketplace updates. The owner-testing release is installable but live hardware and installed-version verification remain open.

## Screenshots

Automated browser captures using fictional receiver and MQTT profiles (not live hardware):

| Desktop · light | Mobile · dark |
|---|---|
| [Overview](docs/screenshots/desktop.png) | [Overview](docs/screenshots/mobile.png) |
| [Graphic EQ](docs/screenshots/desktop-eq.png) | [Graphic EQ](docs/screenshots/mobile-eq.png) |
| [MQTT profile editor](docs/screenshots/desktop-settings.png) | [MQTT profile editor](docs/screenshots/mobile-settings.png) |

## Documentation

- [Capability matrix](docs/capabilities.md)
- [MQTT profiles](docs/mqtt-profiles.md)
- [Adapter development](docs/adapters.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Security](SECURITY.md)
- [Release readiness](docs/release-readiness.md)
- [Changelog](CHANGELOG.md)

## Credits and license

MIT. Thanks to TheFab21, the denonavr maintainers, LaserGuruGuy's protocol research, Crescendo's visual design, Lucide and the Playwrite font project. See [third-party notices](NOTICE.md). Amp Advocate is an independent project, not endorsed by amplifier manufacturers or Home Assistant.
