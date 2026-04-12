from pathlib import Path
from datetime import datetime, timedelta, timezone
import hashlib
import json
import secrets

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse
from psycopg2 import Error as PsycopgError

from app.config import settings
from app.schemas import (
    CreateRowRequest,
    DeleteRowRequest,
    ExecuteQueryRequest,
    ExportQueryRequest,
    FilterRowsRequest,
    LoginRequest,
    RegisterRequest,
    SpecialQueryCreateRequest,
    UpdateRowRequest,
)
from app.services import (
    backup_database,
    backup_table,
    create_row,
    delete_row,
    execute_readonly_query,
    export_query_result,
    filter_table_rows,
    get_column_options,
    get_foreign_keys,
    get_primary_keys,
    get_table_columns,
    get_table_rows,
    get_tables,
    sanitize_readonly_sql,
    update_row,
)
from app.special_queries import (
    add_special_query,
    delete_special_query,
    get_special_query,
    list_special_queries as get_all_special_queries,
)

app = FastAPI(
    title="Database Web API",
    description="HTTP JSON API for PostgreSQL tables: CRUD, filtering, special queries, backups and exports.",
    version="1.0.0",
)


GUI_PATH = Path(__file__).resolve().parent / "gui" / "index.html"
SESSION_COOKIE_NAME = "session_token"
ROLE_USER = "user"
ROLE_SUPERUSER = "superuser"
SESSIONS: dict[str, dict[str, str | datetime]] = {}
USER_ROLE = ROLE_USER
SUPERUSER_ONLY_TABLES = {"client", "employee", "payment", "supplier", "client_employee", "client-employee"}
HIDDEN_TABLES = {"test", "тест"}


def _read_users() -> dict[str, dict[str, str]]:
    path = settings.auth_users_file
    if not path.exists():
        return {}
    raw = path.read_text(encoding="utf-8").strip()
    if not raw:
        return {}
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Users storage is corrupted.")
    return data


def _write_users(users: dict[str, dict[str, str]]) -> None:
    settings.auth_users_file.parent.mkdir(parents=True, exist_ok=True)
    settings.auth_users_file.write_text(
        json.dumps(users, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _hash_password(password: str, salt_hex: str) -> str:
    salt = bytes.fromhex(salt_hex)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return digest.hex()


def _create_user_password_hash(password: str) -> tuple[str, str]:
    salt_hex = secrets.token_hex(16)
    return salt_hex, _hash_password(password, salt_hex)


def _validate_username(username: str) -> str:
    normalized = (username or "").strip()
    if len(normalized) < 3:
        raise ValueError("Логин должен содержать минимум 3 символа.")
    if len(normalized) > 64:
        raise ValueError("Логин слишком длинный.")
    allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")
    if any(ch not in allowed for ch in normalized):
        raise ValueError("Логин может содержать только буквы, цифры, '_' и '-'.")
    return normalized


def _validate_password(password: str) -> str:
    normalized = (password or "").strip()
    if len(normalized) < 4:
        raise ValueError("Пароль должен содержать минимум 4 символа.")
    if len(normalized) > 128:
        raise ValueError("Пароль слишком длинный.")
    return normalized


def _ensure_table_access(session: dict[str, str | datetime], table_name: str) -> None:
    table = (table_name or "").strip().lower()
    role = str(session.get("role") or "")
    if table in HIDDEN_TABLES:
        raise HTTPException(status_code=404, detail="Таблица не найдена.")
    if table in SUPERUSER_ONLY_TABLES and role != ROLE_SUPERUSER:
        raise HTTPException(status_code=403, detail="Доступ к этой таблице разрешен только суперпользователю.")


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _create_session(role: str, username: str) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = _utc_now() + timedelta(minutes=settings.auth_session_ttl_minutes)
    SESSIONS[token] = {"role": role, "username": username, "expires_at": expires_at}
    return token


def _get_session(token: str | None) -> dict[str, str | datetime] | None:
    if not token:
        return None
    session = SESSIONS.get(token)
    if not session:
        return None
    expires_at = session.get("expires_at")
    if not isinstance(expires_at, datetime) or expires_at <= _utc_now():
        SESSIONS.pop(token, None)
        return None
    return session


def _require_auth(request: Request) -> dict[str, str | datetime]:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    session = _get_session(token)
    if not session:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return session


def _require_superuser(session: dict[str, str | datetime] = Depends(_require_auth)) -> dict[str, str | datetime]:
    if session.get("role") != ROLE_SUPERUSER:
        raise HTTPException(status_code=403, detail="Superuser role is required.")
    return session


def _require_superuser_password(
    _session: dict[str, str | datetime] = Depends(_require_superuser),
    superuser_password: str | None = Header(default=None, alias="X-Superuser-Password"),
) -> None:
    if not superuser_password:
        raise HTTPException(status_code=403, detail="Superuser password is required.")
    if not secrets.compare_digest(superuser_password, settings.auth_superuser_password):
        raise HTTPException(status_code=403, detail="Invalid superuser password.")


def _handle_error(exc: Exception) -> None:
    if isinstance(exc, ValueError):
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if isinstance(exc, LookupError):
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if isinstance(exc, PsycopgError):
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc
    raise HTTPException(status_code=500, detail=f"Internal error: {exc}") from exc


@app.get("/")
def gui_home():
    if not GUI_PATH.exists():
        raise HTTPException(status_code=404, detail="GUI file not found.")
    return FileResponse(GUI_PATH)


@app.get("/api/health")
def healthcheck():
    return {"status": "ok"}


@app.post("/api/auth/login")
def login(payload: LoginRequest, response: Response):
    username = _validate_username(payload.username)
    password = _validate_password(payload.password)

    role = USER_ROLE
    is_superuser_login = username == settings.auth_superuser_login
    if is_superuser_login:
        if not secrets.compare_digest(password, settings.auth_superuser_password):
            raise HTTPException(status_code=401, detail="Неверный логин или пароль.")
        role = ROLE_SUPERUSER
    else:
        users = _read_users()
        user_record = users.get(username)
        if not user_record:
            raise HTTPException(status_code=401, detail="Неверный логин или пароль.")
        salt_hex = user_record.get("salt", "")
        password_hash = user_record.get("password_hash", "")
        if not salt_hex or not password_hash:
            raise HTTPException(status_code=500, detail="Поврежден профиль пользователя.")
        if not secrets.compare_digest(_hash_password(password, salt_hex), password_hash):
            raise HTTPException(status_code=401, detail="Неверный логин или пароль.")
        role = user_record.get("role") or USER_ROLE

    token = _create_session(role, username)
    max_age = settings.auth_session_ttl_minutes * 60
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=max_age,
        httponly=True,
        samesite="lax",
    )
    return {"authenticated": True, "role": role, "username": username}


@app.post("/api/auth/register")
def register(payload: RegisterRequest):
    username = _validate_username(payload.username)
    password = _validate_password(payload.password)
    if username == settings.auth_superuser_login:
        raise HTTPException(status_code=400, detail="Этот логин зарезервирован.")

    users = _read_users()
    if username in users:
        raise HTTPException(status_code=409, detail="Пользователь с таким логином уже существует.")

    salt_hex, password_hash = _create_user_password_hash(password)
    users[username] = {
        "salt": salt_hex,
        "password_hash": password_hash,
        "role": USER_ROLE,
        "created_at": _utc_now().isoformat(),
    }
    _write_users(users)
    return {"registered": True, "username": username, "role": USER_ROLE}


@app.get("/api/auth/me")
def get_current_user(request: Request):
    token = request.cookies.get(SESSION_COOKIE_NAME)
    session = _get_session(token)
    if not session:
        return {"authenticated": False}
    return {"authenticated": True, "role": session["role"], "username": session["username"]}


@app.post("/api/auth/logout")
def logout(response: Response, request: Request):
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if token:
        SESSIONS.pop(token, None)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return {"authenticated": False}


@app.get("/api/tables")
def list_tables(session: dict[str, str | datetime] = Depends(_require_auth)):
    try:
        tables = get_tables()
        role = str(session.get("role") or "")
        tables = [name for name in tables if name.lower() not in HIDDEN_TABLES]
        if role != ROLE_SUPERUSER:
            tables = [name for name in tables if name.lower() not in SUPERUSER_ONLY_TABLES]
        return {"tables": tables}
    except Exception as exc:
        _handle_error(exc)


@app.get("/api/tables/{table_name}/columns")
def list_table_columns(table_name: str, session: dict[str, str | datetime] = Depends(_require_auth)):
    try:
        _ensure_table_access(session, table_name)
        columns = get_table_columns(table_name)
        primary_keys = get_primary_keys(table_name)
        foreign_keys = get_foreign_keys(table_name)
        fk_map = {fk["column_name"]: fk for fk in foreign_keys}
        for col in columns:
            fk = fk_map.get(col["column_name"])
            if fk:
                col["fk_referenced_table"] = fk["referenced_table"]
                col["fk_referenced_column"] = fk["referenced_column"]
        return {"table": table_name, "primary_keys": primary_keys, "columns": columns}
    except Exception as exc:
        _handle_error(exc)


@app.get("/api/tables/{table_name}/columns/{column_name}/options")
def list_column_options(
    table_name: str,
    column_name: str,
    referenced_table: str | None = Query(default=None),
    referenced_column: str | None = Query(default=None),
    session: dict[str, str | datetime] = Depends(_require_auth),
):
    try:
        _ensure_table_access(session, table_name)
        options = get_column_options(
            table_name, column_name,
            referenced_table=referenced_table,
            referenced_column=referenced_column,
        )
        return {"options": options}
    except Exception as exc:
        _handle_error(exc)


@app.get("/api/tables/{table_name}/rows")
def list_table_rows(
    table_name: str,
    request: Request,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    session: dict[str, str | datetime] = Depends(_require_auth),
):
    try:
        _ensure_table_access(session, table_name)
        skip = {"limit", "offset"}
        filters = {k: v for k, v in request.query_params.items() if k not in skip}
        rows = get_table_rows(table_name, filters=filters, limit=limit, offset=offset)
        return {"table": table_name, "count": len(rows), "rows": rows}
    except Exception as exc:
        _handle_error(exc)


@app.post("/api/tables/{table_name}/filter")
def filter_rows(table_name: str, payload: FilterRowsRequest, session: dict[str, str | datetime] = Depends(_require_auth)):
    try:
        _ensure_table_access(session, table_name)
        rows = filter_table_rows(table_name, payload)
        return {"table": table_name, "count": len(rows), "rows": rows}
    except Exception as exc:
        _handle_error(exc)


@app.post("/api/tables/{table_name}/rows")
def insert_row(table_name: str, payload: CreateRowRequest, session: dict[str, str | datetime] = Depends(_require_auth)):
    try:
        _ensure_table_access(session, table_name)
        row = create_row(table_name, payload.data)
        return {"table": table_name, "row": row}
    except Exception as exc:
        _handle_error(exc)


@app.put("/api/tables/{table_name}/rows")
def edit_row(table_name: str, payload: UpdateRowRequest, session: dict[str, str | datetime] = Depends(_require_auth)):
    try:
        _ensure_table_access(session, table_name)
        row = update_row(table_name, payload.pk, payload.data)
        return {"table": table_name, "row": row}
    except Exception as exc:
        _handle_error(exc)


@app.delete("/api/tables/{table_name}/rows")
def remove_row(table_name: str, payload: DeleteRowRequest, session: dict[str, str | datetime] = Depends(_require_auth)):
    try:
        _ensure_table_access(session, table_name)
        row = delete_row(table_name, payload.pk)
        return {"table": table_name, "deleted": row}
    except Exception as exc:
        _handle_error(exc)


@app.get("/api/queries/special")
def list_special_queries(_: dict[str, str | datetime] = Depends(_require_auth)):
    return {
        "queries": [{"id": item["id"], "title": item["title"]} for item in get_all_special_queries()],
    }


@app.post("/api/queries/special")
def create_special_query(
    payload: SpecialQueryCreateRequest,
    _: dict[str, str | datetime] = Depends(_require_auth),
):
    try:
        safe_sql = sanitize_readonly_sql(payload.sql)
        item = add_special_query(payload.title, safe_sql)
        return {"query": {"id": item["id"], "title": item["title"]}}
    except Exception as exc:
        _handle_error(exc)


@app.post("/api/queries/special/{query_id}/execute")
def execute_special_query(query_id: str, _: dict[str, str | datetime] = Depends(_require_auth)):
    query = get_special_query(query_id)
    if not query:
        raise HTTPException(status_code=404, detail=f"Unknown special query id: {query_id}")
    try:
        columns, rows = execute_readonly_query(query["sql"])
        return {
            "query_id": query_id,
            "title": query["title"],
            "columns": columns,
            "count": len(rows),
            "rows": rows,
        }
    except Exception as exc:
        _handle_error(exc)


@app.delete("/api/queries/special/{query_id}")
def remove_special_query(query_id: str, _: dict[str, str | datetime] = Depends(_require_auth)):
    try:
        deleted = delete_special_query(query_id)
        return {"deleted": {"id": deleted["id"], "title": deleted["title"]}}
    except Exception as exc:
        _handle_error(exc)


@app.post("/api/queries/execute")
def execute_query(payload: ExecuteQueryRequest, _: dict[str, str | datetime] = Depends(_require_auth)):
    try:
        columns, rows = execute_readonly_query(payload.sql, payload.params)
        return {"columns": columns, "count": len(rows), "rows": rows}
    except Exception as exc:
        _handle_error(exc)


@app.post("/api/backups/table/{table_name}")
def create_table_backup(table_name: str, session: dict[str, str | datetime] = Depends(_require_auth)):
    try:
        _ensure_table_access(session, table_name)
        path = backup_table(table_name)
        return {
            "table": table_name,
            "backup_file": str(path),
            "file_name": path.name,
            "download_url": f"/api/backups/files/{path.name}",
        }
    except Exception as exc:
        _handle_error(exc)


@app.post("/api/backups/database")
def create_db_backup(_: None = Depends(_require_superuser_password)):
    try:
        path = backup_database()
        return {
            "backup_file": str(path),
            "file_name": path.name,
            "download_url": f"/api/backups/files/{path.name}",
        }
    except Exception as exc:
        _handle_error(exc)


@app.get("/api/backups/files/{file_name}")
def download_backup_file(file_name: str, _: dict[str, str | datetime] = Depends(_require_auth)):
    try:
        safe_name = Path(file_name).name
        if safe_name != file_name:
            raise ValueError("Invalid backup file name.")
        file_path = settings.backup_dir / safe_name
        if not file_path.exists() or not file_path.is_file():
            raise LookupError("Backup file not found.")
        return FileResponse(file_path, filename=safe_name)
    except Exception as exc:
        _handle_error(exc)


@app.post("/api/exports/query-results")
def export_query(payload: ExportQueryRequest, _: dict[str, str | datetime] = Depends(_require_auth)):
    try:
        path = export_query_result(
            raw_sql=payload.sql,
            params=payload.params,
            file_format=payload.format,
            filename_prefix=payload.filename_prefix,
        )
        return {
            "export_file": str(path),
            "file_name": path.name,
            "download_url": f"/api/exports/files/{path.name}",
        }
    except Exception as exc:
        _handle_error(exc)


@app.get("/api/exports/files/{file_name}")
def download_exported_file(file_name: str, _: dict[str, str | datetime] = Depends(_require_auth)):
    try:
        safe_name = Path(file_name).name
        if safe_name != file_name:
            raise ValueError("Invalid export file name.")
        file_path = settings.export_dir / safe_name
        if not file_path.exists() or not file_path.is_file():
            raise LookupError("Export file not found.")
        return FileResponse(file_path, filename=safe_name)
    except Exception as exc:
        _handle_error(exc)
