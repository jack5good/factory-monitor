from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

app = FastAPI()
templates = Jinja2Templates(directory="app/templates")

STATUSES = ["稼働中", "停止", "アラーム"]
records = []


class RecordIn(BaseModel):
    machine: str
    status: Literal["稼働中", "停止", "アラーム"]


def filter_records(machine: str = "", status: str = "", date: str = "") -> list:
    result = records
    if machine:
        result = [r for r in result if r["machine"] == machine]
    if status:
        result = [r for r in result if r["status"] == status]
    if date:
        result = [r for r in result if r["time"].startswith(date)]
    return list(reversed(result))


@app.get("/", response_class=HTMLResponse)
def index(request: Request, machine: str = "", status: str = "", date: str = ""):
    machines = sorted({r["machine"] for r in records})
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
    record = {
        "time": datetime.now(ZoneInfo("Asia/Tokyo")).strftime("%Y-%m-%d %H:%M:%S"),
        "machine": data.machine,
        "status": data.status,
    }
    records.append(record)
    return record
