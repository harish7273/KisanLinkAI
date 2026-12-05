import http.server
import json
import os
import sqlite3
import threading
import unittest
from contextlib import ExitStack

from kisan_backend.turso_db import TursoConnection, TursoError


class _MockHranaHandler(http.server.BaseHTTPRequestHandler):
    db_conn = None
    streams = {}

    def log_message(self, format, *args):
        return

    def do_POST(self):
        if self.path != "/v2/pipeline":
            self.send_response(404)
            self.end_headers()
            return
        if self.headers.get("Authorization") != "Bearer test_turso_tok":
            self.send_response(401)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        results = []
        baton = body.get("baton") or "stream_1"

        for req in body.get("requests", []):
            rtype = req.get("type")
            if rtype == "close":
                results.append({"type": "ok", "response": {"type": "close"}})
                continue
            stmt = req["stmt"]
            sql = stmt["sql"]
            args = []
            for a in stmt.get("args", []):
                t = a["type"]
                if t == "null":
                    args.append(None)
                elif t == "integer":
                    args.append(int(a["value"]))
                elif t == "float":
                    args.append(float(a["value"]))
                elif t == "blob":
                    import base64
                    args.append(base64.b64decode(a["base64"]))
                else:
                    args.append(a["value"])

            try:
                cur = self.db_conn.cursor()
                cur.execute(sql, args)
                cols = [{"name": d[0]} for d in (cur.description or [])]
                rows = []
                for r in cur.fetchall() if cur.description else []:
                    encoded_row = []
                    for v in r:
                        if v is None:
                            encoded_row.append({"type": "null"})
                        elif isinstance(v, bool):
                            encoded_row.append({"type": "integer", "value": "1" if v else "0"})
                        elif isinstance(v, int):
                            encoded_row.append({"type": "integer", "value": str(v)})
                        elif isinstance(v, float):
                            encoded_row.append({"type": "float", "value": v})
                        else:
                            encoded_row.append({"type": "text", "value": str(v)})
                    rows.append(encoded_row)
                results.append({
                    "type": "ok",
                    "response": {
                        "type": "execute",
                        "result": {
                            "cols": cols,
                            "rows": rows,
                            "affected_row_count": cur.rowcount,
                            "last_insert_rowid": str(cur.lastrowid) if cur.lastrowid else None,
                        },
                    },
                })
            except Exception as exc:
                results.append({"type": "error", "error": {"message": str(exc)}})

        out = json.dumps({"baton": baton, "results": results}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)


class TestTursoHranaAdapter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _MockHranaHandler.db_conn = sqlite3.connect(":memory:", check_same_thread=False)
        cls.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _MockHranaHandler)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        _MockHranaHandler.db_conn.close()

    def test_01_full_sqlite_semantics_and_rollback(self):
        conn = TursoConnection(f"libsql://127.0.0.1:{self.port}", "test_turso_tok")
        # Override normalized https:// for local plain http test server
        conn._endpoint = f"http://127.0.0.1:{self.port}/v2/pipeline"
        try:
            cur = conn.cursor()
            cur.execute("CREATE TABLE items (id TEXT PRIMARY KEY, qty INTEGER, price REAL);")
            cur.execute("INSERT INTO items (id, qty, price) VALUES (?, ?, ?);", ("i1", 10, 42.5))
            conn.commit()

            row = conn.execute("SELECT id, qty, price FROM items WHERE id = ?;", ("i1",)).fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(row[0], "i1")
            self.assertEqual(row["qty"], 10)
            self.assertAlmostEqual(row["price"], 42.5)
            d = dict(row)
            self.assertEqual(d, {"id": "i1", "qty": 10, "price": 42.5})

            # Trigger rollback check
            cur.execute("INSERT INTO items (id, qty, price) VALUES (?, ?, ?);", ("i2", 5, 11.0))
            conn.rollback()
            row2 = conn.execute("SELECT id FROM items WHERE id = ?;", ("i2",)).fetchone()
            self.assertIsNone(row2)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
