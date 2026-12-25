"""Pack the Python that runs in the browser into the Serverpod server's web folder.

    python cloud/build_web.py

Run it after changing anything in agent/ or cloud/web_runtime/. With --check it only
reports whether the packed copy is up to date.
"""

import io
import sys
import zipfile
from pathlib import Path

CLOUD = Path(__file__).resolve().parent
OUT = CLOUD / "kira_unit_server" / "web" / "app" / "agent.zip"
# The parts of agent/ that need a desktop: the Gradio app, its theme and the CLI.
DESKTOP_ONLY = {"__main__.py", "review.py", "test.py", "theme.py", "ui.py"}


def build() -> bytes:
    agent = CLOUD.parent / "agent"
    files = {f"agent/{p.name}": p for p in agent.glob("*.py") if p.name not in DESKTOP_ONLY}
    files["kira_web.py"] = CLOUD / "web_runtime" / "kira_web.py"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name in sorted(files):
            # Fixed date and line endings, so the same source gives the same file everywhere.
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            zf.writestr(info, files[name].read_bytes().replace(b"\r\n", b"\n"))
    return buf.getvalue()


if __name__ == "__main__":
    data = build()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_bytes() != data:
            sys.exit(f"{OUT.name} is out of date. Run: python cloud/build_web.py")
        print(f"{OUT.name} is up to date")
    else:
        OUT.write_bytes(data)
        print(f"Wrote {OUT} ({len(data) // 1024} KB)")
