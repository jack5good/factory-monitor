import json
import random
import time
import urllib.request

API_URL = "http://localhost:8000/api/records"
MACHINES = ["NC旋盤1号機", "NC旋盤2号機", "マシニングセンタ1号機"]
STATUSES = ["稼働中", "停止", "アラーム"]

current = {m: None for m in MACHINES}

while True:
    machine = random.choice(MACHINES)
    status = random.choices(STATUSES, weights=[6, 3, 1])[0]
    if status != current[machine]:
        body = json.dumps({"machine": machine, "status": status}).encode("utf-8")
        req = urllib.request.Request(
            API_URL, data=body, headers={"Content-Type": "application/json"}, method="POST"
        )
        with urllib.request.urlopen(req) as res:
            print(res.status, machine, status)
        current[machine] = status
    time.sleep(3)
