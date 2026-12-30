# Capability matrix — v0.4.1

**Evidence levels:** E = existing registered HA entity/service; S = reviewed upstream source; D = documented candidate; A = advertised by a receiver or captured fixture; R = live receiver report required at runtime; H = physical setter/readback validation. Offline tests are not H. A missing response is unknown, not proof of non-support.

| Page / capability | Read | Write | Transport / evidence and restrictions |
|---|---|---|---|
| Overview: power, source, volume, mute, sound mode | E | E | Exact enrolled main media player; supported-feature flags and current availability; volume ceiling |
| Input Mode (separate from source) | R | conditional | SD, advertised options + fresh response; ARC/eARC indication is read-only; sensitive |
| Sound category and mode | E | E | Existing selects/media player; actual advertised choices |
| Quick/Smart Select | E/R | conditional | MSQUICK 1–4 recall only, advertised four presets and fresh reported state; confirmation; disabled below application limit 100%; stored volume not inspectable |
| Audio input/format, active speakers, video info | E | no | Existing diagnostic sensors and sample rate/channel format read queries where exposed; no inferred upmix attribution |
| Auro-Matic Preset / Auro-3D Mode | R | conditional | PSAUROPR / PSAUROMODE, separate options, confirmed Auro-Matic upmix/native AURO contexts |
| Auro-Matic Strength | R | conditional | PSAUROST 00–15; only exact 0–15/step 1 advertisement and fresh applicable receiver response; live read and write not verified |
| Center Spread / Neural:X / Speaker Virtualizer | R | conditional | PSCES / PSNEURAL / PSSPV; mode-gated |
| Cinema EQ / Loudness Management | R | conditional | PSCINEMA EQ. / PSLOM; advertisement + fresh state |
| Dialogue Control / LFE / Bass Sync | R | conditional / LFE read only | PSDIC / PSLFE / PSBSC; numeric bounds require positive advertisement |
| Dialogue Enhancer / DRC / Restorer / other existing processing | E | E | Only enrolled existing controls |
| IMAX audio settings | R | conditional | PSIMAX / PSIMAXAUD, IMAX context |
| Audyssey MultEQ, Dynamic EQ, Dynamic Volume, Reference Offset | E | E | Existing entities; do not modify calibration data |
| LFC / Containment / Surround Compensation | R | conditional | PSLFC / PSCNTAMT / PSSURLEV; bounded by advertisement |
| Dirac Live | R | no | PSDIRAC; no setter until filter mapping checked |
| Tone control | E/R | E/conditional | Existing entity or PSTONE CTRL |
| Bass / treble | E/R | E/read-only supplemental | Numeric wire mapping pending |
| Graphic EQ per frequency / graphical EQ | R | conditional | Setup API full curve, editable menu, valid channel and MultEQ off; advanced opt-in |
| Channel trims / subwoofer / preset | E | E | Existing available entity; exact registered channel |
| Speaker layout / amp assignment | R | no | Read-only reported layout; safe layout assignment and recovery not implemented |
| Distance, crossover, calibration levels, speaker configuration | R | conditional | SSSDE / SSCFR / SSLEV / SSSPC; configured channels only, metric unit and discrete crossover list; sensitive with fresh readback |
| Front A/B | R | conditional | PSFRONT, sensitive routing change |
| Zone power, volume, mute, source | E | E | Exact registered Zone2/Zone3 media player; no unconfigured zone control |
| Zone 2 L/R output levels | R | no | Z2CV? combined read, Z2CVFL / Z2CVFR candidate; per-channel mapping pending |
| Zone 2 bass, treble, stereo/mono, HPF; All Zone Stereo | R | no | Zone-scoped queries only; no supplemental setters |
| Zone sleep, fixed/variable output, limits | E/unknown | E/unknown | Existing exposed entity only; advanced setup not implemented |
| Source list, names, visibility | E/R | E/no | Source selection existing; SSFUN / SSSOD reports only |
| Input assignment incl HDMI/optical/coax/analog, per-input level | unknown | no | Web setup editor not implemented |
| HDMI monitor and audio output | R | conditional | VSMONI / VSAUDIO, sensitive |
| HDMI control, ARC configuration, switching, passthrough, power-off | R | conditional | Setup API type 3; editable menu fields, advanced opt-in, sensitive confirmation |
| Video processing, Auto Lip Sync | R | conditional | VSVPM / SSHOSALS |
| Audio delay, format, HDCP, resolution, HDR, color | E/R | E/conditional | Existing diagnostic sensors; per-input format/HDCP selectors only when explicit options advertised |
| Front display brightness | R | conditional | DIM |
| Remote navigation / setup / info / option | S | S | Existing receiver API, one-shot; no readback claim |
| Diagnostics / refresh | E/R | n/a | Sanitized export omits IDs, names, addresses, state contents; bounded refresh |
| MQTT entity-backed | E | E | One explicit device, selected stable entity refs and recognized MC331 automatic profile |
| MQTT topic-based | R | conditional | Exact namespace/topics; non-retained fresh matching state, configured ranges and conditions |

Conditional supplemental setters require the reviewed upstream runtime, healthy existing Telnet connection, available main zone, receiver advertisement and fresh current applicable state. Hardware validation is outstanding; do not infer support from this table. The bridge uses only fixed allowlisted commands, not generic remote command submission. Only display pages with relevant capabilities; unknown candidates appear in diagnostics.

## Sources reviewed

- TheFab21 1.12.0, commit `2d8940a744f46ff7479b16ee09b9360269b208b6`.
- denonavr 1.3.3 and current source commit `a8209c44f036661b2ec3e908510464f7904263a2`.
- LaserGuruGuy/denon_avr X3900H-generation Deviceinfo and Telnet fixture and protocol documentation.
- Private companion capability audit: used as research guidance only; private inventory not redistributed.

Setup API accesses only fixed allowlisted paths on the enrolled receiver’s private IP using the shared HA HTTP client; no redirects, no background polling, no unrestricted proxy. Local HTTP 11080 matches the existing integration; use a trusted LAN. Additional controls require a separate advanced-control opt-in, fresh response and backend validation.

See [v0.2.0 evidence](v0.2.0-verification.md) for exact current verification levels and limits, including hardware volume-limit reads.


## Contextual supplemental sound (v0.4.1)

Support evidence (Deviceinfo, parsed replies, exact X3900H manual), applicability (confirmed mode, power, source, audio format and where relevant channel information) and availability (retrieving, verified, temporarily unavailable, stale, unverified, communication failure) are separate. Missing fields do not remove evidence. Unsupported candidates are not functional controls. Only a current contextual reply plus matching advertised options/bounds permits writes. Historical reports are diagnostic only. See [verification](v0.4.1-verification.md) and [troubleshooting](troubleshooting.md).
