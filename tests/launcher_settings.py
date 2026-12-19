#!/usr/bin/env python3
"""Exercise the launcher with a local socket and a mock Claude executable."""

import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile

LAUNCHER = Path(__file__).resolve().parents[1] / "packaging" / "clodex"

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    auth = root / "auth.json"
    auth.write_text("{}")
    mock = root / "claude"
    mock.write_text("""#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
Path(os.environ['MOCK_OUTPUT']).write_text(json.dumps({'args': sys.argv[1:], 'base': os.environ['ANTHROPIC_BASE_URL']}))
""")
    mock.chmod(0o755)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(10)
        port = listener.getsockname()[1]
        processes = []
        values = ['one"\\\n\t\x01 café', 'two"\\\r\x1f']
        for i, value in enumerate(values):
            env = os.environ.copy()
            env.update({
                "CLODEX_CODEX_AUTH": str(auth), "CLODEX_CLAUDE_BIN": str(mock),
                "CLODEX_HOST": "127.0.0.1", "CLODEX_PORT": str(port),
                "XDG_STATE_HOME": str(root / "state"), "MOCK_OUTPUT": str(root / str(i)),
                "CLODEX_MODEL": value, "CLODEX_SMALL_MODEL": value,
                "CLODEX_FABLE_MODEL": "", "CLODEX_OPUS_MODEL": "", "CLODEX_SONNET_MODEL": "",
                "CLODEX_MAX_CONTEXT_TOKENS": value, "CLODEX_AUTO_COMPACT_WINDOW": value,
            })
            processes.append(subprocess.Popen([str(LAUNCHER), "--example", value], env=env))
        for process in processes:
            assert process.wait(timeout=10) == 0
        for i, value in enumerate(values):
            result = json.loads((root / str(i)).read_text())
            args = result["args"]
            assert args[0] == "--settings" and args[2:] == ["--example", value]
            settings = json.loads(args[1])["env"]
            assert settings == {
                "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{port}",
                "ANTHROPIC_AUTH_TOKEN": "clodex", "ANTHROPIC_SMALL_FAST_MODEL": value,
                "ANTHROPIC_DEFAULT_HAIKU_MODEL": value, "ANTHROPIC_MODEL": value,
                "CLAUDE_CODE_MAX_CONTEXT_TOKENS": value, "CLAUDE_CODE_AUTO_COMPACT_WINDOW": value,
            }
            assert result["base"] == settings["ANTHROPIC_BASE_URL"]
        assert not (root / "state" / "clodex" / "clodex-settings.json").exists()
print("launcher settings: ok")
