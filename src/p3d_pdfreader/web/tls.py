"""HTTPS fuer den Web-Server (ohne Qt): Zertifikat waehlen oder selbst erzeugen, TLS-Server.

Reihenfolge: ``--cert``/``--key`` > eigenes Zertifikat ``config\\https\\server.crt`` + ``server.key`` (z. B. von der IT,
wird nie veraendert) > selbstsigniertes ``selfsigned.crt``/``.key`` (wird hier erzeugt, braucht ``cryptography``)."""
from __future__ import annotations

import hashlib
import ipaddress
import logging
import socket
import ssl
import sys
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path

from ..paths import config_dir

VALID_DAYS = 825
RENEW_DAYS = 30

log = logging.getLogger(__name__)


class TlsError(Exception):
    """Verstaendliche Meldung, warum HTTPS nicht starten kann."""


def folder() -> Path:
    return config_dir() / "https"


def certificate_files(cert: str = "", key: str = "") -> tuple[Path, Path | None]:
    """(Zertifikat, Schluessel). Schluessel ``None``: er steht mit in der Zertifikatsdatei."""
    if key and not cert:
        raise TlsError("--key braucht auch --cert.")
    if cert:
        return Path(cert), Path(key) if key else None
    own_cert, own_key = folder() / "server.crt", folder() / "server.key"
    if own_cert.is_file() or own_key.is_file():
        if not (own_cert.is_file() and own_key.is_file()):
            raise TlsError(f"In {folder()} fehlt server.crt oder server.key (beide gehören zusammen).")
        return own_cert, own_key
    return ensure_self_signed(folder())


def ensure_self_signed(target: Path) -> tuple[Path, Path]:
    """Vorhandenes selbstsigniertes Zertifikat weiterverwenden, sonst neu erzeugen. Neu nur, wenn es fehlt, bald
    ablaeuft oder der Rechnername nicht passt - Kollegen, die ihm vertrauen, muessten es sonst erneut installieren."""
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
    except ImportError:
        raise TlsError("Für ein selbstsigniertes Zertifikat fehlt das Paket 'cryptography' "
                       f"(pip install cryptography). Alternativ server.crt und server.key nach {folder()} legen "
                       "oder --cert/--key angeben.") from None

    cert_file, key_file = target / "selfsigned.crt", target / "selfsigned.key"
    host = socket.gethostname()
    now = datetime.now(timezone.utc)
    if cert_file.is_file() and key_file.is_file():
        try:
            old = x509.load_pem_x509_certificate(cert_file.read_bytes())
            names = old.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            known = {n.casefold() for n in names.get_values_for_type(x509.DNSName)}
            if host.casefold() in known and old.not_valid_after_utc - now > timedelta(days=RENEW_DAYS):
                server_context(cert_file, key_file)                   # passt der Schluessel zum Zertifikat?
                return cert_file, key_file
        except (OSError, ValueError, x509.ExtensionNotFound, TlsError):
            pass

    dns = list(dict.fromkeys(n for n in (host, socket.getfqdn(), "localhost") if n and n.isascii()))
    ips = ["127.0.0.1"]
    try:
        ips += [info[4][0] for info in socket.getaddrinfo(host, None, socket.AF_INET)]
    except OSError:
        pass
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, dns[0][:64]),
                      x509.NameAttribute(NameOID.ORGANIZATION_NAME, "P3D PDF Reader (selbstsigniert)")])
    cert = (x509.CertificateBuilder()
            .subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=VALID_DAYS))
            .add_extension(x509.SubjectAlternativeName(
                [x509.DNSName(n) for n in dns]
                + [x509.IPAddress(ipaddress.ip_address(ip)) for ip in dict.fromkeys(ips)]), critical=False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.KeyUsage(digital_signature=True, key_encipherment=True, content_commitment=False,
                                         data_encipherment=False, key_agreement=False, key_cert_sign=False,
                                         crl_sign=False, encipher_only=False, decipher_only=False), critical=True)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .sign(key, hashes.SHA256()))
    target.mkdir(parents=True, exist_ok=True)
    key_file.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
    cert_file.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return cert_file, key_file


def server_context(cert: Path, key: Path | None) -> ssl.SSLContext:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    try:
        # password: bei verschluesseltem Schluessel sofort Fehler statt Eingabeaufforderung (haengt im Hintergrund)
        context.load_cert_chain(cert, key, password=lambda: "")
    except (OSError, ssl.SSLError, ValueError) as exc:
        raise TlsError(f"Zertifikat/Schlüssel nicht lesbar ({cert}): {exc}. Erwartet wird PEM mit unverschlüsseltem "
                       "Schlüssel.") from None
    return context


def describe(cert: Path) -> list[str]:
    """Zeilen fuer Konsole/Log: Datei, Fingerabdruck und - mit ``cryptography`` - Inhalt des Zertifikats."""
    lines = [f"Zertifikat: {cert}"]
    try:
        text = cert.read_text(encoding="ascii", errors="ignore")
        begin, end = "-----BEGIN CERTIFICATE-----", "-----END CERTIFICATE-----"
        pem = text[text.index(begin):text.index(end) + len(end)]          # erstes = Server-Zertifikat
        digest = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest().upper()
        lines.append("  SHA-256: " + ":".join(digest[i:i + 2] for i in range(0, len(digest), 2)))
        from cryptography import x509
        c = x509.load_pem_x509_certificate(pem.encode())
        lines.append(f"  Ausgestellt für: {c.subject.rfc4514_string()}")
        lines.append(f"  Ausgestellt von: {c.issuer.rfc4514_string()}")
        names = c.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        lines.append("  Gültig für: " + ", ".join(str(n.value) for n in names))
        lines.append(f"  Gültig bis: {c.not_valid_after_utc:%d.%m.%Y}")
    except Exception:  # noqa: BLE001 - nur Anzeige, nie ein Grund, den Server nicht zu starten
        pass
    return lines


class TlsServer(ThreadingHTTPServer):
    """TLS je Verbindung; der Handshake passiert erst beim Lesen im Verbindungs-Thread (blockiert ``accept`` nicht)."""

    def __init__(self, address, handler, context: ssl.SSLContext) -> None:
        super().__init__(address, handler)
        self.context = context

    def get_request(self):
        sock, address = self.socket.accept()
        return self.context.wrap_socket(sock, server_side=True, do_handshake_on_connect=False), address

    def handle_error(self, request, client_address) -> None:
        exc = sys.exc_info()[1]
        if isinstance(exc, (ssl.SSLError, ConnectionError)):      # http:// auf HTTPS-Port, Zertifikat abgelehnt
            log.info("%s TLS-Verbindung abgebrochen: %s", client_address[0], exc)
            return
        super().handle_error(request, client_address)
