"""The source of the guide's passes and the API calls of the generator (tools/guide_ia/passes.py).

`source_zip` reads the Rover of deploy/spaces_exemples/rover.json back through the platform itself: a throw-away server on a
temporary folder applies the Project Starter and exports the whole « Paquet IA », whose data and pages the passes hand out bit by
bit. `apply` imports a pass the way the screen does: preview, then apply with the changes of existing items confirmed.
"""
import json
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE))

from tools.api_client import ApiFailure, Client  # noqa: E402

PASSWORD = "Rover-Guide-2026!"
SOURCE_KEY = "RVSRC"
ALL = "pages,tests,requirements,tickets,story,functions,ports,parts,flows,risks,dfmea"


def client(port, password=PASSWORD):
    c = Client("http://127.0.0.1:{}".format(port))
    try:
        c.login("admin", "admin", new_password=password)
    except ApiFailure:
        c = Client("http://127.0.0.1:{}".format(port))
        c.login("admin", password)
    return c


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start(data_dir, port):
    """A development server of this checkout on `data_dir`; returns the process once it answers."""
    proc = subprocess.Popen([sys.executable, str(BASE / "app_dynamite_agile.py"), "--dev-admin", "--port", str(port),
                             "--data-dir", str(data_dir)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                return proc
        except OSError:
            time.sleep(0.15)
    proc.kill()
    raise SystemExit("Le serveur de développement ne répond pas sur le port {}.".format(port))


def source_zip(out):
    """The whole Rover as an AI package (cached in out/source.zip)."""
    cached = Path(out) / "source.zip"
    if cached.exists():
        return cached.read_bytes()
    rover = json.loads((BASE / "deploy" / "spaces_exemples" / "rover.json").read_text(encoding="utf-8"))
    rover["project"]["key"] = SOURCE_KEY
    with tempfile.TemporaryDirectory() as tmp:
        port = free_port()
        proc = start(Path(tmp), port)
        try:
            c = client(port)
            c.post("/api/starter/apply", {"file": rover})
            _st, _h, data = c.raw_get("/api/aipack/{}/export.zip?sections={}&pages=all&files=0&en=none".format(SOURCE_KEY, ALL))
        finally:
            proc.terminate()
            proc.wait(10)
    cached.write_bytes(data)
    return data


def apply(c, key, data, name):
    """Preview, then apply: the new lines as ticked by default, the changes of existing items confirmed."""
    base = "/api/aipack/{}/import".format(key)
    view = c.upload(base + "?mode=preview", data, "application/zip", name)
    confirm = [e["id"] for e in view.get("entries", []) + view.get("translations", []) if e.get("kind") in ("update", "i18n:changed")]
    query = "?mode=apply" + ("&confirm=" + urllib.parse.quote(",".join(str(i) for i in confirm)) if confirm else "")
    done = c.upload(base + query, data, "application/zip", name)
    print("   preview {} · applied {} · refused {} · translations {}".format(view.get("counts"), done.get("applied"), done.get("refused"),
                                                                            done.get("translations")))
    refused = [e for e in view.get("entries", []) if e.get("kind") == "refused"]
    for e in refused[:8]:
        print("   refused:", e.get("section"), e.get("label"), "—", e.get("reason"))
    return view, done
