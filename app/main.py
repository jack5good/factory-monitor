import os
from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo

import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

DATABASE_URL = os.environ["DATABASE_URL"]
JST = ZoneInfo("Asia/Tokyo")
STATUSES = ["稼働中", "停止", "アラーム"]

app = FastAPI()
templates = Jinja2Templates(directory="app/templates")


def get_conn():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


with get_conn() as conn:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS records (
            id SERIAL PRIMARY KEY,
            time TIMESTAMP NOT NULL,
            machine TEXT NOT NULL,
            status TEXT NOT NULL
        )
    """)


class RecordIn(BaseModel):
    machine: str
    status: Literal["稼働中", "停止", "アラーム"]


def filter_records(machine: str = "", status: str = "", date: str = "") -> list:
    sql = "SELECT to_char(time, 'YYYY-MM-DD HH24:MI:SS') AS time, machine, status FROM records WHERE 1=1"
    params = []
    if machine:
        sql += " AND machine = %s"
        params.append(machine)
    if status:
        sql += " AND status = %s"
        params.append(status)
    if date:
        sql += " AND time::date = %s"
        params.append(date)
    sql += " ORDER BY id DESC"
    with get_conn() as conn:
        return conn.execute(sql, params).fetchall()


@app.get("/", response_class=HTMLResponse)
def index(request: Request, machine: str = "", status: str = "", date: str = ""):
    with get_conn() as conn:
        rows = conn.execute("SELECT DISTINCT machine FROM records ORDER BY machine").fetchall()
    machines = [r["machine"] for r in rows]
    return templates.TemplateResponse(request, "index.html", {
        "records": filter_records(machine, status, date),
        "machines": machines,
        "statuses": STATUSES,
        "selected": {"machine": machine, "status": status, "date": date},
    })


@app.get("/api/records")
def list_records(machine: str = "", status: str = "", date: str = ""):
    return filter_records(machine, status, date)


@app.post("/api/records", status_code=201)
def create_record(data: RecordIn):
    now = datetime.now(JST).replace(tzinfo=None)
    with get_conn() as conn:
        return conn.execute(
            "INSERT INTO records (time, machine, status) VALUES (%s, %s, %s) "
            "RETURNING to_char(time, 'YYYY-MM-DD HH24:MI:SS') AS time, machine, status",
            (now, data.machine, data.status),
        ).fetchone()
