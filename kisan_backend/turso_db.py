import base64
from typing import Any, Dict, Iterable, List, Optional, Sequence
import httpx


class TursoError(Exception):
    pass


class TursoRow:
    """sqlite3.Row-compatible row wrapper supporting index, key, len, and dict(row)."""

    def __init__(self, columns: Sequence[str], values: Sequence[Any]):
        self._columns = list(columns)
        self._values = list(values)
        self._map = {col: val for col, val in zip(self._columns, self._values)}

    def keys(self) -> List[str]:
        return list(self._columns)

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, int):
            return self._values[key]
        if key in self._map:
            return self._map[key]
        raise KeyError(key)

    def __contains__(self, key: object) -> bool:
        return key in self._map

    def __len__(self) -> int:
        return len(self._values)

    def __iter__(self):
        return iter(self._values)

    def __repr__(self) -> str:
        return repr(self._map)


def _encode_arg(val: Any) -> Dict[str, Any]:
    if val is None:
        return {"type": "null"}
    if isinstance(val, bool):
        return {"type": "integer", "value": "1" if val else "0"}
    if isinstance(val, int):
        return {"type": "integer", "value": str(val)}
    if isinstance(val, float):
        return {"type": "float", "value": val}
    if isinstance(val, (bytes, bytearray)):
        return {"type": "blob", "base64": base64.b64encode(bytes(val)).decode("ascii")}
    return {"type": "text", "value": str(val)}


def _decode_cell(cell: Dict[str, Any]) -> Any:
    ctype = cell.get("type")
    if ctype == "null" or ctype is None:
        return None
    if ctype == "integer":
        return int(cell["value"])
    if ctype == "float":
        return float(cell["value"])
    if ctype == "blob":
        return base64.b64decode(cell.get("base64", ""))
    return cell.get("value")


def _normalize_sql_url(url: str) -> str:
    clean = url.strip().rstrip("/")
    if clean.startswith("libsql://"):
        clean = "https://" + clean[len("libsql://"):]
    return clean + "/v2/pipeline"


class TursoCursor:
    def __init__(self, conn: "TursoConnection"):
        self._conn = conn
        self._rows: List[TursoRow] = []
        self._pos = 0
        self.rowcount = -1
        self.lastrowid = None

    def execute(self, sql: str, params: Iterable[Any] = ()):
        stripped = sql.strip()
        upper = stripped.upper()
        if upper.startswith("PRAGMA JOURNAL_MODE") or upper.startswith("PRAGMA FOREIGN_KEYS"):
            return self

        is_read = (
            upper.startswith("SELECT")
            or upper.startswith("PRAGMA")
            or upper.startswith("WITH ")
            or " RETURNING " in upper
        )
        stmt = {"sql": sql, "args": [_encode_arg(p) for p in (params or ())]}

        if not is_read:
            self._conn._queue.append(stmt)
            if len(self._conn._queue) >= 80:
                self._conn._flush_queue()
            self._rows = []
            self._pos = 0
            return self

        self._conn._flush_queue()
        res = self._conn._send([{"type": "execute", "stmt": stmt}])[0]
        cols = [c.get("name", f"col_{i}") for i, c in enumerate(res.get("cols", []))]
        self._rows = [
            TursoRow(cols, [_decode_cell(cell) for cell in row])
            for row in res.get("rows", [])
        ]
        self._pos = 0
        self.rowcount = res.get("affected_row_count", len(self._rows))
        self.lastrowid = res.get("last_insert_rowid")
        return self

    def fetchone(self) -> Optional[TursoRow]:
        if self._pos >= len(self._rows):
            return None
        row = self._rows[self._pos]
        self._pos += 1
        return row

    def fetchall(self) -> List[TursoRow]:
        rem = self._rows[self._pos:]
        self._pos = len(self._rows)
        return rem


class TursoConnection:
    """Stateful Hrana v2 HTTPS connection wrapper matching sqlite3 connection semantics."""

    def __init__(self, database_url: str, auth_token: str):
        self._endpoint = _normalize_sql_url(database_url)
        self._headers = {
            "Authorization": f"Bearer {auth_token.strip()}",
            "Content-Type": "application/json",
        }
        self._client = httpx.Client(timeout=30.0)
        self._baton: Optional[str] = None
        self._in_tx = False
        self._queue: List[Dict[str, Any]] = []
        self._closed = False

    def cursor(self) -> TursoCursor:
        return TursoCursor(self)

    def execute(self, sql: str, params: Iterable[Any] = ()):
        cur = self.cursor()
        return cur.execute(sql, params)

    def _send(self, requests_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        payload: Dict[str, Any] = {"requests": requests_list}
        if self._baton:
            payload["baton"] = self._baton
        resp = self._client.post(self._endpoint, headers=self._headers, json=payload)
        if resp.status_code >= 400:
            raise TursoError(f"Turso HTTP {resp.status_code}: {resp.text[:300]}")
        data = resp.json()
        self._baton = data.get("baton")
        outputs = []
        for idx, item in enumerate(data.get("results", [])):
            if item.get("type") == "error":
                err = item.get("error", {})
                raise TursoError(err.get("message") or str(err))
            response_obj = item.get("response", {})
            if response_obj.get("type") == "execute":
                outputs.append(response_obj.get("result", {}))
            else:
                outputs.append({})
        return outputs

    def _ensure_tx(self):
        if not self._in_tx:
            self._send([{"type": "execute", "stmt": {"sql": "BEGIN"}}])
            self._in_tx = True

    def _flush_queue(self):
        if not self._queue:
            return
        self._ensure_tx()
        batch = [{"type": "execute", "stmt": s} for s in self._queue]
        self._queue.clear()
        self._send(batch)

    def execute_ddl_ignore_errors(self, statements: Sequence[str]):
        """Execute idempotent ALTER/trigger DDL without poisoning transaction state."""
        for sql in statements:
            try:
                self._client.post(
                    self._endpoint,
                    headers=self._headers,
                    json={"requests": [{"type": "execute", "stmt": {"sql": sql}}, {"type": "close"}]},
                )
            except Exception:
                pass

    def commit(self):
        if self._closed:
            return
        self._flush_queue()
        if self._in_tx:
            self._send([{"type": "execute", "stmt": {"sql": "COMMIT"}}, {"type": "close"}])
            self._baton = None
            self._in_tx = False

    def rollback(self):
        if self._closed:
            return
        self._queue.clear()
        if self._in_tx:
            try:
                self._send([{"type": "execute", "stmt": {"sql": "ROLLBACK"}}, {"type": "close"}])
            except Exception:
                pass
            self._baton = None
            self._in_tx = False

    def close(self):
        if self._closed:
            return
        if self._in_tx and self._baton:
            try:
                self._send([{"type": "close"}])
            except Exception:
                pass
        self._baton = None
        self._in_tx = False
        self._closed = True
        self._client.close()
