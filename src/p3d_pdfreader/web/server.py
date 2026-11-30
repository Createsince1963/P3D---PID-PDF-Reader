r"""Web-Server des P3D PDF Readers (nur Standardbibliothek + PyMuPDF/openpyxl aus ``core``).

Jeder Browser bekommt eine Sitzung (Cookie) mit eigenen Scan-Ergebnissen. PDFs kommen aus den Quellordnern des
Servers (``config\paths.json`` oder ``--source``, z. B. UNC-Freigaben) oder werden hochgeladen. Der Browser sieht nie
Serverpfade als Eingabe - nur IDs der eingelesenen PDFs; gelesen wird nur, was unter einem Quellordner liegt oder
hochgeladen wurde. PDFs werden nur gelesen; Ausgaben (Redline, Excel, CSV, ZIP) entstehen in einem Temp-Ordner und
gehen als Download an den Browser.

PyMuPDF ist nicht threadsicher - alle Zugriffe laufen ueber ``PDF_LOCK``."""
from __future__ import annotations

import argparse
import json
import logging
import mimetypes
import secrets
import shutil
import socket
import ssl
import sys
import tempfile
import threading
import time
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from ..constants import APP_NAME
from ..core import type_filter
from ..paths import PathSettings, file_timestamp, logs_dir, patterns_file, tool_root
from . import context, outputs, tls

STATIC = Path(__file__).resolve().parents[1] / "assets" / "web"
HELP = Path(__file__).resolve().parents[1] / "assets" / "help"      # Handbuch der Desktop-App (nur ausgeliefert)
MAX_BODY = 8 * 1024 * 1024         # Byte je JSON-Anfrage (Reviewtabelle, "wie angezeigt")
PDF_LOCK = outputs.PDF_LOCK
SESSION_TTL = 12 * 3600            # Sekunden ohne Zugriff, dann wird die Sitzung (inkl. Uploads) verworfen
MAX_UPLOAD = 300 * 1024 * 1024     # Byte je Datei
MAX_RENDER_PIXELS = 16_000_000
COOKIE = "p3d_pdfreader_sid"
log = logging.getLogger("p3d_pdfreader.web")
HttpError = outputs.HttpError


def version() -> str:
    try:
        return (tool_root() / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return "0.0.0"


# ---- Daten -> JSON ---------------------------------------------------------------------------------------------
def _hits(tag) -> list:
    """Fundstellen in Navigationsreihenfolge: Seite, dann von oben nach unten, links nach rechts."""
    hits = tag.hits or ([(0, tag.rect)] if tag.rect else [])
    return [[p, [round(v, 1) for v in r]] for p, r in sorted(hits, key=lambda h: (h[0], round(h[1][1]), h[1][0]))]


def file_json(fid: int, r, origin: str) -> dict:
    return {"id": fid, "name": r.name, "origin": origin, "drawing_no": r.drawing_no,
            "created": r.created.strftime("%Y-%m-%d %H:%M") if r.created else "", "author": r.author_display,
            "checked": r.checked, "revision": r.revision, "revision_date": r.revision_date,
            "revision_text": r.revision_text, "plot_user": r.plot_user, "pages": r.pages, "size_kb": r.size_kb,
            "tags": len(r.tags), "duplicates": sum(1 for t in r.tags if t.duplicate), "error": r.error}


def tag_json(t, store=None) -> dict:
    """``store`` = ``ReviewStore`` der PDF: Audit-/Review-Spalten (Review, Aenderung, ..., Datum, User) mitliefern."""
    out = {"type": t.type, "tag": t.tag, "count": t.count, "pages": t.pages_text, "page": t.page,
           "duplicate": t.duplicate, "hits": _hits(t)}
    if store is not None:
        from ..core.review_store import FIELDS
        out["audit"] = dict(zip(FIELDS, store.values(t.type, t.tag)))
    return out


def review_lists() -> dict:
    """Auswahllisten der Audit-Spalten (eine Quelle: core/review_store.py)."""
    from ..core.review_store import CHANGE_VALUES, REVIEW_ACCEPTED, REVIEW_FAULTY, REVIEW_VALUES
    return {"review_values": list(REVIEW_VALUES), "change_values": list(CHANGE_VALUES),
            "review_faulty": list(REVIEW_FAULTY), "review_accepted": list(REVIEW_ACCEPTED)}


def review_store(result):
    from ..core.review_store import ReviewStore
    return ReviewStore(result.path)


def save_audit(result, changes: list, user: str = "") -> int:
    """Audit-Eintraege aus dem Browser speichern (neuer Stand in ``data\\reviews``, wie "Review speichern" der
    Desktop-App). Geladen wird der neueste Stand, nur die geaenderten Felder werden gesetzt - Eintraege anderer
    Nutzer bleiben erhalten. ``user`` = Name aus dem Browser (sonst der Windows-Benutzer des Servers)."""
    from ..core.review_store import EDIT_FIELDS, key
    known = {(t.type, t.tag) for t in result.tags}
    store = review_store(result)
    n = 0
    for c in changes:
        typ, tag, field, value = str(c.get("type", "")), str(c.get("tag", "")), str(c.get("field", "")), \
            str(c.get("value", "") or "")[:2000]
        if field not in EDIT_FIELDS or (typ, tag) not in known:
            continue
        store.set(typ, tag, field, value)
        if user:
            store.entries[key(typ, tag)]["User"] = user[:80]
        n += 1
    if n:
        store.save()
    return n


# ---- Sitzungen ---------------------------------------------------------------------------------------------------
class ScanJob:
    def __init__(self) -> None:
        self.total = 0
        self.done = 0
        self.current = ""
        self.finished = False
        self.cancelled = False
        self.error = ""


class Session:
    def __init__(self, sid: str) -> None:
        self.id = sid
        self.lock = threading.Lock()
        self.results: dict[int, tuple] = {}         # id -> (PdfResult, Herkunft "server"/"upload")
        self.next_id = 1
        self.job: ScanJob | None = None
        self.upload_dir: Path | None = None
        self.seen = time.time()

    def add(self, result, origin: str) -> int:
        with self.lock:
            # gleiche Datei erneut eingelesen -> alten Eintrag ersetzen (Pfadvergleich nach resolve())
            key = str(result.path.resolve()).casefold()
            for fid, (old, _o) in list(self.results.items()):
                if str(old.path.resolve()).casefold() == key:
                    del self.results[fid]
            fid = self.next_id
            self.next_id += 1
            self.results[fid] = (result, origin)
            return fid

    def get(self, fid: int):
        with self.lock:
            item = self.results.get(fid)
        if item is None:
            raise KeyError(f"PDF {fid} ist nicht eingelesen")
        return item[0]

    def files(self) -> list[dict]:
        with self.lock:
            items = list(self.results.items())
        return [file_json(fid, r, origin) for fid, (r, origin) in items]

    def uploads(self) -> Path:
        if self.upload_dir is None:
            self.upload_dir = Path(tempfile.mkdtemp(prefix="p3d_pdfreader_upload_"))
        return self.upload_dir

    def close(self) -> None:
        if self.job and not self.job.finished:
            self.job.cancelled = True
        if self.upload_dir:
            shutil.rmtree(self.upload_dir, ignore_errors=True)


class App:
    """Zustand des Servers: Quellordner und Sitzungen."""

    def __init__(self, extra_sources: list[str] | None = None) -> None:
        self.extra_sources = [str(Path(s).resolve()) for s in (extra_sources or [])]
        self.sessions: dict[str, Session] = {}
        self.lock = threading.Lock()

    def sources(self) -> list[Path]:
        seen, out = set(), []
        for s in PathSettings.load().active_sources() + self.extra_sources:
            p = Path(s).resolve()
            if str(p).casefold() not in seen:
                seen.add(str(p).casefold())
                out.append(p)
        return out

    def session(self, sid: str | None) -> Session:
        now = time.time()
        with self.lock:
            for key, s in list(self.sessions.items()):
                if now - s.seen > SESSION_TTL and (s.job is None or s.job.finished):
                    s.close()
                    del self.sessions[key]
            s = self.sessions.get(sid or "")
            if s is None:
                s = Session(secrets.token_urlsafe(24))
                self.sessions[s.id] = s
            s.seen = now
            return s

    def start_scan(self, session: Session, indices: list[int] | None, pipes: bool = False) -> ScanJob:
        from ..core.extract import find_pdfs, read_pdf
        from ..core.patterns import load

        sources = self.sources()
        chosen = [p for i, p in enumerate(sources) if (indices is None or i in indices) and p.exists()]
        job = ScanJob()
        session.job = job

        def run() -> None:
            try:
                pat = load(patterns_file())
                files = find_pdfs(chosen)
                job.total = len(files)
                for path in files:
                    if job.cancelled:
                        break
                    job.current = path.name
                    with PDF_LOCK:
                        result = read_pdf(path, pat, pipes)
                    session.add(result, "server")
                    job.done += 1
            except Exception as exc:  # noqa: BLE001 - Fehler an den Browser melden statt den Server zu stoppen
                job.error = f"{type(exc).__name__}: {exc}"
                log.exception("Scan")
            finally:
                job.finished = True

        threading.Thread(target=run, daemon=True, name=f"scan-{session.id[:6]}").start()
        return job


# ---- Ausgaben (web/outputs.py) -----------------------------------------------------------------------------------
build_redline = outputs.build_redline
build_review = outputs.build_review
build_export_xlsx = outputs.build_export_xlsx
build_export_csv = outputs.build_export_csv


def _keys(data) -> dict | None:
    return {int(k): v for k, v in data.items()} if isinstance(data, dict) and data else None


def render_png(result, page: int, zoom: float, clip: tuple | None, mono: bool = False) -> bytes:
    """Seite (sichtbare Lage) als PNG; ``zoom`` = Pixel je PDF-Punkt, ``clip`` = Ausschnitt in Seitenkoordinaten,
    ``mono`` = monochrom (schwarz auf weiss, nur Ansicht)."""
    import pymupdf

    from ..core.render import page_pixmap
    with PDF_LOCK, pymupdf.open(result.path) as doc:
        if not 0 <= page < doc.page_count:
            raise KeyError(f"Seite {page + 1} gibt es nicht")
        pg = doc[page]
        rect = pg.rect if clip is None else pymupdf.Rect(clip) & pg.rect
        if rect.is_empty:
            raise ValueError("Ausschnitt liegt ausserhalb der Seite")
        zoom = max(0.05, min(zoom, 40.0))
        if rect.width * rect.height * zoom * zoom > MAX_RENDER_PIXELS:
            zoom = (MAX_RENDER_PIXELS / (rect.width * rect.height)) ** 0.5
        pix = page_pixmap(pg, pymupdf.Matrix(zoom, zoom), clip=rect, mono=mono)
        return pix.tobytes("png")


def page_sizes(result) -> list:
    import pymupdf
    with PDF_LOCK, pymupdf.open(result.path) as doc:
        return [[round(p.rect.width, 2), round(p.rect.height, 2)] for p in doc]


def lan_addresses(port: int, scheme: str = "http") -> list[str]:
    """Adressen, unter denen Kollegen den Server erreichen (Rechnername und IPv4-Adressen)."""
    host = socket.gethostname()
    out = [f"{scheme}://{host}:{port}/"]
    try:
        for info in socket.getaddrinfo(host, None, socket.AF_INET):
            url = f"{scheme}://{info[4][0]}:{port}/"
            if url not in out and not info[4][0].startswith("127."):
                out.append(url)
    except OSError:
        pass
    return out


# ---- HTTP --------------------------------------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    server_version = "P3DPDFReader"
    app: App = None  # type: ignore[assignment]   # wird in make_server gesetzt
    secure = False                                  # HTTPS (make_server mit context)

    def log_message(self, fmt: str, *args) -> None:
        log.info("%s %s", self.address_string(), fmt % args)

    # -- Hilfen --
    @property
    def _cookie(self) -> str:
        # eigener Name: ein Secure-Cookie wuerde spaeter das gleichnamige HTTP-Cookie dieses Rechners blockieren
        return f"{COOKIE}_s" if self.secure else COOKIE

    def _session(self) -> Session:
        jar = cookies.SimpleCookie(self.headers.get("Cookie", ""))
        sid = jar[self._cookie].value if self._cookie in jar else None
        s = self.app.session(sid)
        self._new_sid = s.id if s.id != sid else None
        return s

    def _send(self, status: int, body: bytes, ctype: str, headers: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        if getattr(self, "_new_sid", None):
            secure = "; Secure" if self.secure else ""
            self.send_header("Set-Cookie", f"{self._cookie}={self._new_sid}; Path=/; HttpOnly; SameSite=Strict{secure}")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, data, status: int = 200) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _download(self, name: str, data: bytes, inline: bool = False) -> None:
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        if name.endswith(".xlsx"):
            ctype = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ascii_name = name.encode("ascii", "replace").decode().replace("?", "_").replace('"', "_")
        disposition = f"{'inline' if inline else 'attachment'}; filename=\"{ascii_name}\"; " \
                      f"filename*=UTF-8''{_quote(name)}"
        self._send(200, data, ctype, {"Content-Disposition": disposition})

    def _body(self, limit: int = MAX_BODY) -> bytes:
        length = int(self.headers.get("Content-Length") or 0)
        if length > limit:
            raise HttpError(413, "Datei zu gross")
        return self.rfile.read(length) if length else b""

    def _payload(self) -> dict:
        try:
            data = json.loads(self._body() or b"{}")
        except ValueError:
            raise HttpError(400, "Ungueltige Anfrage") from None
        return data if isinstance(data, dict) else {}

    def _results(self, s: Session, ids) -> list:
        if ids is None:
            with s.lock:
                return [(fid, r) for fid, (r, _o) in s.results.items()]
        return [(int(i), s.get(int(i))) for i in ids]

    # -- Routing --
    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_HEAD(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def _dispatch(self, method: str) -> None:
        self._new_sid = None
        try:
            url = urlparse(self.path)
            parts = [unquote(p) for p in url.path.split("/") if p]
            if parts and parts[0] == "handbuch":
                return self._help(parts[1:], url.path)
            if not parts or parts[0] != "api":
                return self._static(url.path)
            s = self._session()
            q = {k: v[-1] for k, v in parse_qs(url.query).items()}
            view = self._view()
            context.apply_tag_edit()
            with type_filter.using(view.exclude):        # Prueftypen nur fuer diese Anfrage
                self._api(method, parts[1:], q, s, view)
        except HttpError as exc:
            self._json({"error": str(exc)}, exc.status)
        except KeyError as exc:
            self._json({"error": str(exc.args[0] if exc.args else exc)}, 404)
        except (ValueError, TypeError) as exc:
            self._json({"error": str(exc)}, 400)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # noqa: BLE001
            log.exception("Anfrage %s", self.path)
            self._json({"error": f"{type(exc).__name__}: {exc}"}, 500)

    def _view(self) -> context.View:
        """Ansichtswahl des Browsers aus dem Kopf ``X-View`` (URL-kodiertes JSON)."""
        raw = self.headers.get("X-View", "")
        try:
            return context.View.parse(json.loads(unquote(raw)) if raw else {})
        except ValueError:
            return context.View()

    def _help(self, parts: list[str], path: str) -> None:
        if not parts and not path.endswith("/"):          # relative Verweise (img/...) brauchen den Schraegstrich
            return self._send(301, b"", "text/plain", {"Location": "/handbuch/"})
        target = (HELP / "/".join(parts or ["handbuch.html"])).resolve()
        if not target.is_file() or HELP not in target.parents:
            raise HttpError(404, "Nicht gefunden")
        ctype = {".js": "text/javascript", ".html": "text/html"}.get(target.suffix) \
            or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self._send(200, target.read_bytes(), ctype + ("; charset=utf-8" if ctype.startswith("text/") else ""))

    def _static(self, path: str) -> None:
        rel = path.lstrip("/") or "index.html"
        target = (STATIC / rel).resolve()
        if not target.is_file() or STATIC not in target.parents:
            raise HttpError(404, "Nicht gefunden")
        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or target.suffix in (".js", ".json", ".svg"):
            ctype = {".js": "text/javascript", ".svg": "image/svg+xml"}.get(target.suffix, ctype) + "; charset=utf-8"
        self._session()                                    # Cookie schon mit der Seite setzen
        self._send(200, target.read_bytes(), ctype)

    def _api(self, method: str, parts: list[str], q: dict, s: Session, view: context.View) -> None:
        route = (method, parts[0] if parts else "")
        if route == ("GET", "info"):
            sources = self.app.sources()
            return self._json({"app": APP_NAME, "version": version(), **review_lists(),
                               **context.Shared(view.two_tag).info(),
                               "sources": [{"index": i, "path": str(p), "exists": p.exists()}
                                           for i, p in enumerate(sources)]})
        if route == ("GET", "types"):                      # Prueftypen-Dialog: Anzahl je Typ ohne Vorfilter
            return self._json(outputs.type_counts([r for _i, r in self._results(s, None)]))
        if route == ("POST", "scan"):
            if s.job and not s.job.finished:
                raise HttpError(409, "Es laeuft bereits ein Scan")
            d = self._payload()
            idx = d.get("sources")
            self.app.start_scan(s, None if idx is None else [int(i) for i in idx], bool(d.get("pipes")))
            return self._json({"started": True})
        if route == ("GET", "scan"):
            j = s.job
            return self._json({"running": bool(j and not j.finished), "total": j.total if j else 0,
                               "done": j.done if j else 0, "current": j.current if j else "",
                               "error": j.error if j else "", "finished": bool(j and j.finished)})
        if route == ("POST", "cancel"):
            if s.job:
                s.job.cancelled = True
            return self._json({"cancelled": True})
        if route == ("POST", "clear"):
            with s.lock:
                s.results.clear()
            return self._json({"cleared": True})
        if route == ("POST", "upload"):
            return self._upload(s)
        if route == ("GET", "files"):
            if len(parts) == 1:
                return self._json(s.files())
            return self._file_api(s, int(parts[1]), parts[2] if len(parts) > 2 else "", q, view)
        if route == ("GET", "tags"):                       # Blatt "Alle Tags"
            shared = context.Shared(view.two_tag)
            plain = context.View(view.exclude, view.two_tag, view.join, False, view.removed)
            rows = []
            for fid, r in self._results(s, None):
                rows.extend({"file": fid, "pdf": r.name, "drawing_no": r.drawing_no, **row}
                            for row in context.tag_rows(r, shared, plain, tag_json))
            return self._json(rows)
        if route == ("POST", "report"):                    # Offline-HTML-Bericht (Variante 1) als Download
            d = self._payload()
            from .report import write_report
            results = [r for _i, r in self._results(s, d.get("ids")) if not r.error]
            if not results:
                raise HttpError(400, "Keine PDFs für den Bericht")
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "bericht.html"
                with PDF_LOCK:
                    write_report(results, out, redline=bool(d.get("redline", True)), review=bool(d.get("review", True)),
                                 title=str(d.get("title") or "Offline-Bericht")[:80], view=view)
                name = f"PDF_Reader_Bericht_{file_timestamp()}.html"
                return self._download(name, out.read_bytes())
        if route == ("POST", "audit"):                     # Audit-Spalten speichern (wie "Review speichern")
            d = self._payload()
            r = s.get(int(d["id"]))
            n = save_audit(r, list(d.get("changes") or []), str(d.get("user") or "").strip())
            return self._json({"saved": n, "tags": context.tag_rows(r, context.Shared(view.two_tag), view, tag_json)})
        if route == ("POST", "autofill"):                  # Autofill OK: erst zaehlen, mit "apply" speichern
            d = self._payload()
            r = s.get(int(d["id"]))
            shared = context.Shared(view.two_tag)
            n = outputs.autofill_ok(r, shared, str(d.get("user") or "").strip(), bool(d.get("apply")))
            return self._json({"changed": n, "tags": context.tag_rows(r, shared, view, tag_json)})
        if route == ("POST", "remove"):                    # Zeilen aus dem Review nehmen / wiederherstellen
            d = self._payload()
            r = s.get(int(d["id"]))
            n = outputs.set_removed(r, d.get("pairs"), bool(d.get("removed", True)))
            return self._json({"changed": n, "tags": context.tag_rows(r, context.Shared(view.two_tag), view, tag_json)})
        if route == ("POST", "redline"):
            d = self._payload()
            r = s.get(int(d["id"]))
            shared = context.Shared(view.two_tag)
            table = outputs.table_view(r, shared, view, d.get("table"))
            return self._download(*build_redline(r, d.get("tags"), shared.checker, bool(d.get("mono")), table, shared))
        if route == ("POST", "review"):
            d = self._payload()
            return self._download(*build_review(self._results(s, d.get("ids")), _keys(d.get("tags")),
                                                checker=context.Shared().checker))
        if route == ("POST", "bulk"):
            d = self._payload()
            return self._download(*outputs.build_bulk(self._results(s, d.get("ids")), d, view))
        if route == ("POST", "export"):
            d = self._payload()
            results = [r for _i, r in self._results(s, d.get("ids"))]
            build = build_export_csv if d.get("format") == "csv" else build_export_xlsx
            return self._download(*build(results, context.Shared().checker))
        if route == ("POST", "multitag"):
            d = self._payload()
            return self._download(*outputs.build_multitag(self._results(s, d.get("ids")), d, view))
        if route == ("GET", "linkreview"):
            headers, rows, summary = outputs.link_review(self._results(s, None), context.Shared(view.two_tag))
            return self._json({"headers": headers, "rows": rows, "summary": summary})
        if route == ("POST", "linkreview"):
            return self._download(*outputs.link_review_xlsx(self._results(s, None), context.Shared(view.two_tag)))
        if route == ("POST", "table"):                     # Excel wie angezeigt (Werte kommen aus der Browser-Tabelle)
            return self._download(*outputs.table_xlsx(self._payload()))
        if route == ("POST", "references"):                # Multi-Ansicht: andere Zeichnungen mit diesem Tag
            d = self._payload()
            return self._json(outputs.references(self._results(s, None), s.get(int(d["id"])), int(d["id"]),
                                                 str(d.get("type")), str(d.get("tag")), context.Shared(True)))
        if route == ("POST", "notes"):                     # rote Multi-Tag-Eintraege fuer den Viewer
            d = self._payload()
            return self._json(outputs.notes(s.get(int(d["id"])), context.Shared(True), d.get("placed")))
        if route == ("POST", "viewpdf"):                   # PDF "wie angezeigt"
            d = self._payload()
            return self._download(*outputs.build_view_pdf(s, d))
        raise HttpError(404, "Unbekannte Funktion")

    def _file_api(self, s: Session, fid: int, what: str, q: dict, view: context.View) -> None:
        r = s.get(fid)
        if what == "tags":
            return self._json(context.tag_rows(r, context.Shared(view.two_tag), view, tag_json))
        if what == "pages":
            return self._json(page_sizes(r))
        if what == "render":
            clip = tuple(float(q[k]) for k in ("x0", "y0", "x1", "y1")) if "x0" in q else None
            png = render_png(r, int(q.get("page", 0)), float(q.get("zoom", 1)), clip, q.get("mono") == "1")
            return self._send(200, png, "image/png", {"Cache-Control": "private, max-age=600"})
        if what == "pdf":                                   # Original zum Ansehen im Browser (nur lesen)
            return self._download(r.name, r.path.read_bytes(), inline=True)
        raise HttpError(404, "Unbekannte Funktion")

    def _upload(self, s: Session) -> None:
        name = Path(unquote(self.headers.get("X-File-Name", "upload.pdf"))).name
        if not name.lower().endswith(".pdf"):
            raise HttpError(400, "Nur PDF-Dateien")
        data = self._body(MAX_UPLOAD)
        if not data.startswith(b"%PDF"):
            raise HttpError(400, f"{name} ist keine PDF")
        folder = s.uploads() / secrets.token_hex(4)          # Unterordner: gleichnamige Uploads bleiben getrennt
        folder.mkdir()
        path = folder / name
        path.write_bytes(data)
        from ..core.extract import read_pdf
        from ..core.patterns import load
        with PDF_LOCK:
            result = read_pdf(path, load(patterns_file()), self.headers.get("X-Pipes") == "1")
        fid = s.add(result, "upload")
        return self._json(file_json(fid, result, "upload"))


def _quote(text: str) -> str:
    from urllib.parse import quote
    return quote(text, safe="")


def make_server(host: str, port: int, sources: list[str] | None = None,
                context: ssl.SSLContext | None = None) -> ThreadingHTTPServer:
    """Mit ``context`` laeuft der Server ueber HTTPS, sonst ueber HTTP."""
    handler = type("BoundHandler", (Handler,), {"app": App(sources), "secure": context is not None})
    server = (ThreadingHTTPServer((host, port), handler) if context is None
              else tls.TlsServer((host, port), handler, context))
    server.daemon_threads = True
    return server


def admin_refusal() -> str:
    """Admin-Einstellungen gelten auch fuer den Start ueber Launcher / .bat. Leer = erlaubt."""
    from ..admin import config
    con = config.connect()
    try:
        result = config.SEC.enforce(con)
    finally:
        con.close()
    if not result.ok:
        return result.reason
    return "vom Administrator gesperrt bzw. Lizenz abgelaufen" if config.locked("web") else ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m p3d_pdfreader.web", description=f"{APP_NAME} – Web-Server")
    parser.add_argument("--host", default="127.0.0.1",
                        help="0.0.0.0 = im Netzwerk erreichbar, 127.0.0.1 = nur dieser PC (Standard)")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--source", action="append", default=[],
                        help="zusaetzlicher Quellordner (mehrfach moeglich), ergaenzt config\\paths.json")
    parser.add_argument("--https", action="store_true", help="verschlüsselt (https://) statt http://")
    parser.add_argument("--cert", default="", help="eigenes Zertifikat (PEM), schaltet HTTPS ein")
    parser.add_argument("--key", default="", help="privater Schlüssel zu --cert (PEM, ohne Passwort)")
    parser.add_argument("--version", action="store_true")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):        # Windows-Konsole (cp1252/cp850): Umlaute nie als Absturzgrund
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    if args.version:
        print(f"{APP_NAME} Web {version()}")
        return 0
    from ..core.patterns import write_defaults
    write_defaults(patterns_file())
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(),
                                  logging.FileHandler(logs_dir() / "p3d_pdfreader_web.log", encoding="utf-8")])
    reason = admin_refusal()
    if reason:
        log.error("Web-Server nicht gestartet: %s", reason)
        return 3
    context, cert_file = None, None
    if args.https or args.cert or args.key:
        try:
            cert_file, key_file = tls.certificate_files(args.cert, args.key)
            context = tls.server_context(cert_file, key_file)
        except (tls.TlsError, OSError) as exc:
            log.error("HTTPS nicht möglich: %s", exc)
            return 2
    scheme = "https" if context else "http"
    server = make_server(args.host, args.port, args.source, context)
    app = server.RequestHandlerClass.app
    print(f"{APP_NAME} Web {version()} läuft auf Port {args.port}.", flush=True)
    if args.host in ("0.0.0.0", ""):
        print("Adressen für Kollegen im Firmennetz:", flush=True)
        for url in lan_addresses(args.port, scheme):
            print(f"  {url}", flush=True)
    else:
        print(f"  {scheme}://{'localhost' if args.host == '127.0.0.1' else args.host}:{args.port}/  (nur dieser PC)",
              flush=True)
    if cert_file:
        print("\n".join(tls.describe(cert_file)), flush=True)
    print("Quellordner:", flush=True)
    for p in app.sources() or []:
        print(f"  [{'OK' if p.exists() else 'fehlt'}] {p}", flush=True)
    if not app.sources():
        print("  (keine – im Desktop-Tool unter Einstellungen › Pfade eintragen oder --source angeben;"
              " Hochladen geht immer)", flush=True)
    print("Beenden mit Strg+C.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        for sess in list(app.sessions.values()):
            sess.close()
    return 0
