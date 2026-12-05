"""Control Panel UI command layer (apps/control-panel/site/uicommand.js), ported from the adaptive prototype."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "apps/control-panel/site/uicommand.js"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node required")


def js(expr: str) -> object:
    script = (f"const ui = require({json.dumps(str(MODULE))});"
              f"try {{ console.log(JSON.stringify({{ok: {expr}}})); }} catch (e) {{ console.log(JSON.stringify({{error: e.message}})); }}")
    return json.loads(subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True).stdout)


def test_valid_commands_patch_presentation_only() -> None:
    assert js("ui.patch(ui.DEFAULTS, ui.command('Zeige  nur Blocker'))") == {"ok": {"view": "orders", "density": "normal", "orderState": "RED"}}
    assert js("ui.patch(ui.DEFAULTS, ui.command('kompakt')).density") == {"ok": "compact"}


def test_every_command_is_a_valid_patch() -> None:
    assert js("Object.values(ui.COMMANDS).every(c => ui.patch(ui.DEFAULTS, c))") == {"ok": True}


def test_rejections() -> None:
    assert js("ui.command('eval(1)')") == {"error": "UNKNOWN_COMMAND"}
    assert js("ui.patch(ui.DEFAULTS, {SYNC_VERIFIED: true})") == {"error": "INVALID_PATCH"}  # no gate mutation
    assert js("ui.patch(ui.DEFAULTS, JSON.parse('{\"__proto__\":{}}'))") == {"error": "INVALID_PATCH"}
    assert js("ui.patch(ui.DEFAULTS, {view: 'admin'})") == {"error": "INVALID_PATCH"}
    assert js("ui.patch(ui.DEFAULTS, {})") == {"error": "INVALID_PATCH"}


def test_restore_falls_back_to_defaults() -> None:
    assert js("ui.restore('not json')") == {"ok": {"view": "overview", "density": "normal", "orderState": "ALL"}}
    assert js("ui.restore('{\"density\":\"compact\"}').density") == {"ok": "compact"}
    assert js("ui.restore('{\"approved\":true}').density") == {"ok": "normal"}


def test_panel_loads_layer_before_app() -> None:
    html = (ROOT / "apps/control-panel/site/index.html").read_text(encoding="utf-8")
    assert html.index("uicommand.js") < html.index("app.js")


def test_messages_are_german_and_never_raw() -> None:
    assert js("ui.message('INVALID_PATCH')") == {"ok": "Befehl nicht zulässig (nur Ansicht, Dichte, Ampelfilter)"}
    assert js("ui.message('not-allowed')") == {"ok": "Mikrofonzugriff verweigert"}
    assert js("ui.message('__proto__')") == {"ok": "Fehler: __proto__"}  # own keys only


def test_voice_prefers_on_device_recognition() -> None:
    app = (ROOT / "apps/control-panel/site/app.js").read_text(encoding="utf-8")
    assert "processLocally: true" in app and "Recognition.available(" in app
    assert app.index("voiceMode(Recognition)") < app.index("recognition.start()")
