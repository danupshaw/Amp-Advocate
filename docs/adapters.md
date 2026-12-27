# Adapter development

Adapters are implemented under `custom_components/amp_advocate/adapters.py`, registered by `runtime.ADAPTERS`. Each instance belongs to exactly one enrolled amplifier and implements `start`, `stop`, `caps`, `refresh`, and `send`. Use `Capability` from model.py with an instance-local ID, valid pages, type, bounds/options, zone, evidence, current state and risk. A control must be readable/current and writable before command execution.

Resolve stable registry references and use narrowly scoped HA actions rather than a raw transport. Do not construct commands from uncontrolled input; use validated typed mappings. Share upstream communication facilities, serialize commands, and return honest verification status. Distinguish unconfirmed transmission from hardware acceptance. No writes in lifecycle methods or discovery. Add offline tests for missing dependencies, multi-device isolation, stale state and errors. An adapter is not automatically admitted to the runtime: add its enrollment validator, lifecycle handling, diagnostics and migration before use.

## Development and verification

Use Python 3.13 (Home Assistant 2025.12) or Python 3.14 (Home Assistant 2026.12), Node.js for module syntax validation, and Git. The frontend is served locally and does not need a separate bundler. From the repository root in an isolated environment:

```sh
python -m pip install pyyaml playwright
python -m playwright install chromium
python -m unittest discover -s tests -v
python -m compileall -q custom_components
for f in custom_components/amp_advocate/frontend/*.js; do
  node --input-type=module --check < "$f"
done
python tests/browser.py
```

For the full integration lifecycle smoke check install the exact target Home Assistant version in a separate compatible Python virtual environment, and run `PYTHONPATH=. python tests/ha_smoke.py`. The 2025.12 matrix additionally pins `pycares<5` for dependency compatibility. Hosted CI installs browser system dependencies and runs both lifecycle targets. Browser captures use fictional devices. Neither test invokes live hardware.
