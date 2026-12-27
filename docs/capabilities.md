# Capability matrix — v0.1.0 development candidate

**Evidence levels:** E = existing registered HA entity/service; S = reviewed upstream source; D = documented candidate; A = advertised by a receiver or captured fixture; R = live receiver report required at runtime; H = physical setter/readback validation. Offline tests are not H. A missing response is unknown, not proof of non-support.

| Page / capability | Read | Write | Transport / evidence and restrictions |
|---|---|---|---|
| Overview: power, source, volume, mute, sound mode | E | E | Exact enrolled main media player; supported-feature flags and current availability; volume ceiling |
| Input Mode (separate from source) | R | conditional | SD, advertised options + fresh response; ARC/eARC indication is read-only; sensitive |
| Sound category and mode | E | E | Existing selects/media player; actual advertised choices |
| Quick/Smart Select | E | no | Preset recalls can change volume; safe recall verification pending |
| Audio input/format, active speakers, video info | E | no | Existing diagnostic sensors where exposed; no inferred upmix attribution |
| Auro-Matic Preset / Auro-3D Mode | R | conditional | PSAUROPR / PSAUROMODE, separate options, Auro context |
| Auro-Matic Strength | R | no | PSAUROST; captured 0–15 advertised range; installed library's 1–16 conflict, main branch source 00–15; retain read-only until physical mapping is checked |
| Center Spread / Neural:X / Speaker Virtualizer | R | conditional | PSCES / PSNEURAL / PSSPV; mode-gated |
| Cinema EQ / Loudness Management | R | conditional | PSCINEMA EQ. / PSLOM; advertisement + fresh state |
| Dialogue Control / LFE / Bass Sync | R | no | PSDIC / PSLFE / PSBSC; mapping pending |
| Dialogue Enhancer / DRC / Restorer / other existing processing | E | E | Only enrolled existing controls |
| IMAX audio settings | R | conditional | PSIMAX / PSIMAXAUD, IMAX context |
| Audyssey MultEQ, Dynamic EQ, Dynamic Volume, Reference Offset | E | E | Existing entities; do not modify calibration data |
| LFC / Containment / Surround Compensation | R | conditional | PSLFC / PSCNTAMT / PSSURLEV; bounded by advertisement |
| Dirac Live | R | no | PSDIRAC; no setter until filter mapping checked |
| Tone control | E/R | E/conditional | Existing entity or PSTONE CTRL |
| Bass / treble | E/R | E/read-only supplemental | Numeric wire mapping pending |
| Graphic EQ per frequency / graphical EQ | unknown | no | Setup web API not implemented |
| Channel trims / subwoofer / preset | E | E | Existing available entity; exact registered channel |
| Speaker layout / amp assignment | unknown | no | Advanced configuration not implemented |
| Distance, crossover, calibration levels, speaker configuration | R | no | SSSDE / SSCFR / SSLEV / SSSPC bounded reports; keep distinct from source trims |
| Front A/B | R | conditional | PSFRONT, sensitive routing change |
| Zone power, volume, mute, source | E | E | Exact registered Zone2/Zone3 media player; no unconfigured zone control |
| Zone 2 L/R output levels | unknown | no | Z2CVFL / Z2CVFR candidate; per-channel mapping pending |
| Zone 2 bass, treble, stereo/mono, HPF; All Zone Stereo | R | no | Zone-scoped queries only; no supplemental setters |
| Zone sleep, fixed/variable output, limits | E/unknown | E/unknown | Existing exposed entity only; advanced setup not implemented |
| Source list, names, visibility | E/R | E/no | Source selection existing; SSFUN / SSSOD reports only |
| Input assignment incl HDMI/optical/coax/analog, per-input level | unknown | no | Web setup editor not implemented |
| HDMI monitor and audio output | R | conditional | VSMONI / VSAUDIO, sensitive |
| HDMI control, ARC/eARC configuration, switching, passthrough, power-off | E/unknown | E/unknown | Existing entity only; supplemental setup API not implemented |
| Video processing, Auto Lip Sync | R | conditional | VSVPM / SSHOSALS |
| Audio delay, format, HDCP, resolution, HDR, color | E/unknown | E/unknown | Existing exposed entities only; setup API not implemented |
| Front display brightness | R | conditional | DIM |
| Remote navigation / setup / info / option / channel dialog | S | S | Existing receiver API, one-shot; no readback claim |
| Diagnostics / refresh | E/R | n/a | Sanitized export omits IDs, names, addresses, state contents; bounded refresh |
| MQTT entity-backed | E | E | One explicit device, selected stable entity refs |
| MQTT topic-based | R | conditional | Exact namespace/topics; non-retained fresh matching state, configured ranges and conditions |

Conditional supplemental setters require the reviewed upstream runtime, healthy existing Telnet connection, available main zone, receiver advertisement and fresh current applicable state. Hardware validation is outstanding; do not infer support from this table. The bridge uses only fixed allowlisted commands, not generic remote command submission. Only display pages with relevant capabilities; unknown candidates appear in diagnostics.

## Sources reviewed

- TheFab21 1.12.0, commit `2d8940a744f46ff7479b16ee09b9360269b208b6`.
- denonavr 1.3.3 and current source commit `a8209c44f036661b2ec3e908510464f7904263a2`.
- LaserGuruGuy/denon_avr X3900H-generation Deviceinfo and Telnet fixture and protocol documentation.
- Private companion capability audit: used as research guidance only; private inventory not redistributed.
