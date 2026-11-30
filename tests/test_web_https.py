"""Web-Server ueber HTTPS: selbstsigniertes bzw. eigenes Zertifikat, HTTP bleibt moeglich."""
from __future__ import annotations

import json
import socket
import ssl
import threading
import urllib.error
import urllib.request

import pytest

from p3d_pdfreader.gui import web_control
from p3d_pdfreader.web import tls
from p3d_pdfreader.web.server import make_server

pytest.importorskip("cryptography")


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("P3D_PDFREADER_HOME", str(tmp_path / "home"))
    return tmp_path / "home"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_certificate_is_created_once_and_reused():
    cert, key = tls.certificate_files()
    first = cert.read_bytes()
    assert tls.certificate_files() == (cert, key) and cert.read_bytes() == first
    text = "\n".join(tls.describe(cert))
    assert "SHA-256:" in text and socket.gethostname() in text and "localhost" in text and "127.0.0.1" in text


def test_own_certificate_wins_and_is_never_changed():
    made_cert, made_key = tls.certificate_files()
    own_cert, own_key = tls.folder() / "server.crt", tls.folder() / "server.key"
    own_cert.write_bytes(made_cert.read_bytes())
    with pytest.raises(tls.TlsError):                            # nur eine der beiden Dateien
        tls.certificate_files()
    own_key.write_bytes(made_key.read_bytes())
    assert tls.certificate_files() == (own_cert, own_key)
    own_key.write_text("kaputt", encoding="ascii")
    with pytest.raises(tls.TlsError):
        tls.server_context(*tls.certificate_files())
    assert own_key.read_text(encoding="ascii") == "kaputt"


def test_https_server_verifies_and_stalled_client_does_not_block():
    cert, key = tls.certificate_files()
    srv = make_server("127.0.0.1", 0, [], tls.server_context(cert, key))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    try:
        with socket.create_connection(("127.0.0.1", port)):      # sendet nichts: darf andere nicht blockieren
            client = ssl.create_default_context(cafile=str(cert))  # mit Namenspruefung
            with urllib.request.urlopen(f"https://localhost:{port}/", context=client, timeout=10) as res:
                cookie = res.headers["Set-Cookie"]
        assert cookie.startswith("p3d_pdfreader_sid_s=") and cookie.endswith("; Secure")
        assert web_control.server_scheme(port) == "https"
        with pytest.raises((urllib.error.URLError, OSError)):    # Klartext auf dem HTTPS-Port
            urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=10)
    finally:
        srv.shutdown()
        srv.server_close()


def test_http_stays_default():
    srv = make_server("127.0.0.1", 0, [])
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=10) as res:
            assert "Secure" not in res.headers["Set-Cookie"]
        assert web_control.server_scheme(port) == "http"
    finally:
        srv.shutdown()
        srv.server_close()


def test_app_starts_https_server_as_process():
    assert web_control.https_wanted() is False
    web_control.set_https(True)
    assert web_control.https_wanted() is True
    port = _free_port()
    ctl = web_control.WebServerControl(port, https=True)
    try:
        assert ctl.start(timeout=30) == "started" and ctl.scheme == "https"
        other = web_control.WebServerControl(port)               # laufender Server: Protokoll wird erkannt
        assert other.start() == "external" and other.scheme == "https"
        client = ssl.create_default_context(cafile=str(tls.folder() / "selfsigned.crt"))
        with urllib.request.urlopen(f"https://localhost:{port}/api/info", context=client, timeout=10) as res:
            assert json.loads(res.read())["version"]
    finally:
        ctl.stop()
