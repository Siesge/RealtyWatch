"""Тесты LAN-паринга на уровне устройства, строгой изоляции session_id и передачи сессий."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from fastapi import HTTPException

from app import db, images, lan_sync, server, sessions, settings
from tests import support


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_port(port, timeout=10.0):
    end = time.time() + timeout
    while time.time() < end:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                return True
        except OSError:
            time.sleep(0.05)
    return False


_PEER_SCRIPT = r"""
import json, logging, os, sys
from pathlib import Path
logging.getLogger().addHandler(logging.NullHandler())
import uvicorn
from app import db, exchange, images, lan_sync, runlog, sessions, settings, transfer

d = Path(os.environ["RW_PEER_DIR"])
d.mkdir(parents=True, exist_ok=True)
db.DB_FILE = d / "realty.db"
db.reset()
settings.SETTINGS_FILE = d / "settings.json"
settings.DEVICE_FILE = d / "device.json"
sessions.SESSIONS_FILE = d / "sessions.json"
sessions.BASE_DB_DIR = d
sessions.BASE_LOGS_DIR = d / "logs"
sessions.BASE_DATA_DIR = d / "data"
sessions.manager.reset_cache()
lan_sync.DEVICE_PEERS_FILE = d / "device_peers.json"
lan_sync.SESSION_INBOX_DIR = d / "lan_session_inbox"
lan_sync.reset_runtime_cache()
images.IMAGES = transfer.IMAGES = d / "images"
transfer.BACKUPS = d / "backups"
transfer.DB_DIR = d
exchange.IMPORT_IMAGES = d / "import_images"
runlog.redirect_logs_dir(d / "logs")

cfg = settings.load()
cfg["lan"] = {
    "enabled": True,
    "port": int(os.environ["RW_PEER_LAN_PORT"]),
    "auto_discovery": False,
    "device_id": os.environ["RW_PEER_DEV_ID"],
    "device_name": os.environ["RW_PEER_NAME"],
}
settings.save(cfg)
sessions.manager.ensure_initialized(apply_paths=True)

c = db.connect()
c.close()

# Стартуем только LAN-сервер (для проверки /sync/*) + крошечный управляющий эндпоинт на FastAPI
from fastapi import Body
ctl = lan_sync.service.sync_app

@ctl.post("/__test__/pin")
def _t_pin():
    return lan_sync.service.create_pin()

@ctl.get("/__test__/inbox")
def _t_inbox():
    return {"inbox": lan_sync.service.list_inbox()}

@ctl.post("/__test__/accept")
def _t_accept(body: dict = Body(...)):
    res = lan_sync.service.accept_inbox(body["req_id"], body.get("opts") or {})
    return res

@ctl.get("/__test__/state")
def _t_state():
    cfg_now = settings.load()
    con = db.connect()
    try:
        cnt = lambda t: int(con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
        meta_dev = con.execute("SELECT value FROM meta WHERE key='device_id'").fetchone()
        state = {
            "session_id": cfg_now["session_id"],
            "session_name": cfg_now["session_name"],
            "region_preset": cfg_now["region"]["preset_id"],
            "device_id": cfg_now["lan"]["device_id"],
            "meta_device_id": meta_dev[0] if meta_dev else "",
            "listings": cnt("listings"),
            "likes": cnt("likes"),
            "dislikes": cnt("dislikes"),
            "notes": cnt("notes"),
            "merges": cnt("manual_merges"),
            "peers": cnt("sync_peers"),
            "images": sum(1 for p in images.IMAGES.rglob("*") if p.is_file()) if images.IMAGES.exists() else 0,
            "sessions": [s["id"] for s in sessions.manager.list_sessions()["sessions"]],
        }
    finally:
        con.close()
    return state

lan_sync.service._bind_host = "127.0.0.1"
lan_sync.service._running_port = int(os.environ["RW_PEER_LAN_PORT"])
uvicorn.run(ctl, host="127.0.0.1", port=int(os.environ["RW_PEER_LAN_PORT"]), log_level="warning", log_config=None)
"""


class TestLanSessions(support.Case):
    def _start_local_lan(self, dev_id="dev-a", name="PC-A"):
        port = _free_port()
        cfg = settings.load()
        cfg["lan"] = {
            "enabled": True, "port": port, "auto_discovery": False,
            "device_id": dev_id, "device_name": name,
        }
        settings.save(cfg)
        sessions.manager.ensure_initialized(apply_paths=True)
        lan_sync.service._bind_host = "127.0.0.1"
        ok = lan_sync.service._start(port, auto_discovery=False)
        self.assertTrue(ok)
        self.addCleanup(lan_sync.service.stop)
        return port

    def test_pairing_persists_across_session_switch(self):
        self._start_local_lan()
        # Создаём пира в БД Ялты и экспортируем зеркало
        con = db.connect()
        try:
            con.execute(
                "INSERT INTO sync_peers(device_id, name, ip, port, token_hash, peer_token, paired_at, last_seen) "
                "VALUES('peer-1', 'Ноутбук', '127.0.0.1', 9999, ?, 'tok-peer', '2026-12-01T10:00:00', '2026-12-01T10:00:00')",
                (lan_sync._hash_token("tok-me"),),
            )
            con.commit()
            lan_sync.service._export_peers_mirror(con)
        finally:
            con.close()

        # Создаём новую сессию Симферополь и переключаемся на неё
        simf_id = server.create_session({"name": "Симферополь", "preset_id": "simferopol", "switch": True})["session"]["id"]
        self.assertEqual(settings.load()["session_id"], simf_id)
        peers = lan_sync.service.list_peers()
        self.assertEqual(len(peers), 1)
        self.assertEqual(peers[0]["device_id"], "peer-1")
        self.assertEqual(peers[0]["name"], "Ноутбук")

    def test_session_id_scoping_409_and_legacy_compat(self):
        self._start_local_lan()
        # Создаём вторую сессию, но остаёмся в Ялте
        other_id = server.create_session({"name": "Тверь", "preset_id": "tver", "switch": False})["session"]["id"]

        class _FakeReq:
            def __init__(self, headers):
                self.headers = headers

        # 1) Пустой X-RW-Session-Id при активной yalta-default — совместим с 1.8.x
        lan_sync.service._check_session_match(_FakeReq({}))
        # 2) Совпадающий X-RW-Session-Id — OK
        lan_sync.service._check_session_match(_FakeReq({"X-RW-Session-Id": "yalta-default"}))
        # 3) Сессия есть локально, но не активна — 409 SESSION_INACTIVE
        with self.assertRaises(HTTPException) as e1:
            lan_sync.service._check_session_match(_FakeReq({"X-RW-Session-Id": other_id}))
        self.assertEqual(e1.exception.status_code, 409)
        self.assertEqual(e1.exception.detail["code"], "SESSION_INACTIVE")
        # 4) Сессии нет локально — 409 SESSION_MISSING
        with self.assertRaises(HTTPException) as e2:
            lan_sync.service._check_session_match(_FakeReq({"X-RW-Session-Id": "unknown-session-xyz"}))
        self.assertEqual(e2.exception.status_code, 409)
        self.assertEqual(e2.exception.detail["code"], "SESSION_MISSING")

        # 5) При переключении на Тверь пустой заголовок уже НЕ пропускается
        sessions.manager.switch_session(other_id)
        with self.assertRaises(HTTPException) as e3:
            lan_sync.service._check_session_match(_FakeReq({}))
        self.assertEqual(e3.exception.status_code, 409)
        self.assertEqual(e3.exception.detail["code"], "SESSION_MISSING")

    def test_end_to_end_share_session_selective_and_sync_marks(self):
        my_port = self._start_local_lan(dev_id="dev-sender", name="PC-Sender")
        peer_dir = Path(tempfile.mkdtemp(dir=support.TMP_ROOT, prefix="peer-b-"))
        self.addCleanup(shutil.rmtree, peer_dir, ignore_errors=True)
        peer_port = _free_port()
        env = dict(os.environ)
        env["RW_PEER_DIR"] = str(peer_dir)
        env["RW_PEER_LAN_PORT"] = str(peer_port)
        env["RW_PEER_DEV_ID"] = "dev-receiver"
        env["RW_PEER_NAME"] = "PC-Receiver"
        proc = subprocess.Popen([sys.executable, "-c", _PEER_SCRIPT], env=env, cwd=str(Path(__file__).resolve().parent.parent))
        self.addCleanup(lambda: (proc.terminate(), proc.wait(timeout=5)) if proc.poll() is None else None)
        self.assertTrue(_wait_port(peer_port, 12.0), "LAN peer subprocess did not start")

        # Сопрягаем sender <-> receiver по PIN
        st_p, pin_data = lan_sync._http_call("127.0.0.1", peer_port, "POST", "/__test__/pin", body=b"{}")
        self.assertEqual(st_p, 200)
        pair_res = lan_sync.service.pair_with("127.0.0.1", peer_port, pin_data["pin"])
        self.assertTrue(pair_res["ok"])
        peer_id = pair_res["device_id"]

        # Создаём у отправителя сессию Симферополь с объявлением, фото, лайком, дизлайком, заметкой и ручным дублем
        simf_ctx = sessions.manager.create_session("Симферополь рабочий", preset_id="simferopol", switch=True)
        simf_id = simf_ctx.id
        con = db.connect()
        try:
            con.execute(
                "INSERT INTO listings(source, source_id, title, price, rooms, area, zone, active) "
                "VALUES('cian', '501', 'Квартира Симф', 8500000, 2, 52, 'B', 1)"
            )
            con.execute("INSERT INTO likes(source, source_id, ts) VALUES('cian', '501', '2026-12-01T10:00:00')")
            con.execute("INSERT INTO dislikes(source, source_id, ts) VALUES('cian', '501', '2026-12-01T10:01:00')")
            con.execute("INSERT INTO notes(source, source_id, text, ts) VALUES('cian', '501', 'Секретная заметка', '2026-12-01T10:02:00')")
            con.execute("INSERT INTO manual_merges(source, source_id, group_id, is_primary, ts) VALUES('cian', '501', 'grp-1', 1, '2026-12-01T10:03:00')")
            con.commit()
        finally:
            con.close()
        img_file = images.IMAGES / "cian" / "501.jpg"
        img_file.parent.mkdir(parents=True, exist_ok=True)
        img_file.write_bytes(b"\xff\xd8\xff\xe0" + b"J" * 64)

        # Попытка pull_marks до передачи сессии должна упасть с SESSION_MISSING
        with self.assertRaises(ValueError) as e_miss:
            lan_sync.service.pull_marks(peer_id, ["likes"])
        self.assertIn("нет этой сессии", str(e_miss.exception))

        # Отправитель делится сессией: БД + фото + лайки + дубли, НО БЕЗ дизлайков; заметки отправитель включает,
        # а получатель снимет галочку заметок при приёме!
        share_res = server.lan_share_session({
            "peer_id": peer_id,
            "options": {
                "include_db": True, "include_images": True,
                "include_likes": True, "include_dislikes": False,
                "include_notes": True, "include_merges": True,
            },
        })
        self.assertTrue(share_res["ok"])
        self.assertEqual(share_res["sent_images"], 1)
        self.assertEqual(share_res["counts"]["dislikes"], 0)
        self.assertEqual(share_res["counts"]["likes"], 1)

        # На получателе появился входящий session_share
        st_in, in_data = lan_sync._http_call("127.0.0.1", peer_port, "GET", "/__test__/inbox")
        self.assertEqual(st_in, 200)
        req_items = [x for x in in_data["inbox"] if x["kind"] == "session_share"]
        self.assertEqual(len(req_items), 1)
        req_id = req_items[0]["req_id"]

        # Получатель принимает сессию, снимая галочку заметок, и переключается на неё
        st_acc, acc_res = lan_sync._http_call(
            "127.0.0.1", peer_port, "POST", "/__test__/accept",
            body=json.dumps({
                "req_id": req_id,
                "opts": {
                    "include_db": True, "include_images": True,
                    "include_likes": True, "include_dislikes": True,  # не должно появиться — отправитель не прислал
                    "include_notes": False,  # получатель отказался от заметок
                    "include_merges": True,
                    "switch": True,
                },
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_acc, 200)
        self.assertTrue(acc_res["switched"])
        self.assertEqual(acc_res["session_id"], simf_id)

        # Проверяем состояние получателя: нет утечки device_id отправителя, правильные галочки, есть фото и пир
        st_st, state = lan_sync._http_call("127.0.0.1", peer_port, "GET", "/__test__/state")
        self.assertEqual(st_st, 200)
        self.assertEqual(state["session_id"], simf_id)
        self.assertEqual(state["region_preset"], "simferopol")
        self.assertEqual(state["device_id"], "dev-receiver")
        self.assertEqual(state["meta_device_id"], "dev-receiver")
        self.assertEqual(state["listings"], 1)
        self.assertEqual(state["images"], 1)
        self.assertEqual(state["likes"], 1)
        self.assertEqual(state["dislikes"], 0)
        self.assertEqual(state["notes"], 0)
        self.assertEqual(state["merges"], 1)
        self.assertEqual(state["peers"], 1)

        # Теперь у обоих активна одинаковая сессия — pull_marks работает штатно!
        pm_res = lan_sync.service.pull_marks(peer_id, ["likes"], mode="merge")
        self.assertTrue(pm_res["ok"])
        self.assertEqual(pm_res["incoming_counts"]["likes"], 1)


if __name__ == "__main__":
    unittest.main()
