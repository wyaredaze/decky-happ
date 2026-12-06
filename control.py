import asyncio
import math
import tempfile
import base64
import configparser
import hashlib
import json
import os
import re
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys
import time
import zlib

from urllib.parse import urlsplit

from window import click, click_visible

HOME = Path.home()
APP = "/opt/happ/bin/Happ"
DB = HOME / ".config/Happ/subs.db"
PREF = HOME / ".local/share/HappDeck/default.json"


def run(*args, timeout=8):
    return subprocess.check_output(args, stderr=subprocess.DEVNULL, timeout=timeout)


def selected():
    config = configparser.RawConfigParser(strict=False)
    config.read(HOME / ".config/Happ.conf")
    return {k: config.get("Preferences", "last" + k, fallback="").strip('"')
            for k in ("Server", "ServerName", "ServerHost", "ServerPort", "Subscription", "ServerGuid")}


def pinned():
    value = read_json(PREF,{})
    return value if isinstance(value,dict) else {}


def active():
    daemon = subprocess.run(["pgrep", "-x", "happd"], capture_output=True, text=True)
    return any(subprocess.run(["pgrep", "-P", pid, "-x", "xray"],
                              stdout=subprocess.DEVNULL).returncode == 0
               for pid in daemon.stdout.split())


def status():
    conf = selected()
    pin = pinned()
    return dict(name=conf["ServerName"], connected=active(),
                subscription=conf["Subscription"], default=pin.get("id", conf["Subscription"]),
                profile=pin.get("image", ""))


def ensure():
    if subprocess.run(["pgrep","-u",str(os.getuid()),"-x","Happ"],
                      stdout=subprocess.DEVNULL).returncode:
        run("systemd-run", "--user", "--collect", "--unit=happ-decky-session",
            "--setenv=DISPLAY=:0", "--setenv=QT_LINUX_ACCESSIBILITY_ALWAYS_ON=1", APP)
    import gi
    gi.require_version("Atspi","2.0")
    from gi.repository import Atspi
    for _ in range(24):
        for app in Atspi.get_desktop(0):
            if app.get_name() == "Happ" and app.get_child_count():
                frame = app[0]
                if "4.7.2" not in frame.get_name():
                    raise ValueError("Управление списком проверено на Happ 4.7.2. Версия окна изменилась.")
                if frame.get_child_count():
                    return frame[0], Atspi
        time.sleep(.2)
    raise ValueError("Не удалось открыть окно Happ в игровом режиме.")


class ServerView:
    def __init__(self):
        self.root, self.api = ensure()
        self.win = int(run("xdotool","search","--onlyvisible","--pid",str(self.root.get_process_id()),
                           "--name","^Happ ").splitlines()[0])
        self.width, self.height = self.rect(self.root)[2:]
        self.search = next((n for n in self.root if n.get_role_name()=="text"
                            and self.rect(n)[1] >= 0), None)
        if self.search is None:
            raise ValueError("Откройте раздел Servers в Happ.")
        self.left, y, _, h = self.rect(self.search)
        self.top = y+h+8
        buttons = [self.rect(n) for n in self.root if n.get_role_name()=="button"
                   and y <= self.rect(n)[1] < y+h and self.rect(n)[2]==20]
        if len(buttons)!=2 or self.width < 750:
            raise ValueError("Откройте Servers в Happ при стандартном масштабе.")
        self.right=max(b[0]+b[2] for b in buttons)+10
        self.scroll=next((n for n in self.root if n.get_role_name()=="scroll bar"),None)

    def rect(self,n):
        r=n.get_extents(self.api.CoordType.WINDOW)
        return r.x,r.y,r.width,r.height

    def position(self, value):
        if self.scroll and self.rect(self.scroll)[2]:
            for _ in range(2):
                self.scroll.set_current_value(float(max(0,min(100,value))))
                time.sleep(.15)

    def query(self, text):
        if self.api.Text.get_text(self.search,0,-1)!=text:
            self.search.set_text_contents(text)
            time.sleep(.75)
        self.position(0)

    def capture(self):
        self.buf=run("ffmpeg","-loglevel","quiet","-f","x11grab","-window_id",str(self.win),
                     "-i",os.environ["DISPLAY"],"-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-")
        if len(self.buf)!=self.width*self.height*3:
            raise ValueError("Размер окна изменился. Откройте список ещё раз.")

    def pixels(self,x,y,w,h):
        return [self.buf[(i*self.width+x)*3:(i*self.width+x+w)*3] for i in range(y,y+h)]

    def image(self,x,y,w,h):
        def chunk(tag,data):
            return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))
        raw=b"".join(b"\0"+row for row in self.pixels(x,y,w,h))
        png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))
        png+=chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b"")
        return "data:image/png;base64,"+base64.b64encode(png).decode()

    def headers(self):
        by_y={}
        for n in self.root:
            x,y,w,h=self.rect(n)
            if n.get_role_name()=="button" and (w,h)==(20,20) and self.top<=y<self.height-24:
                by_y.setdefault(y,[]).append((x,n))
        return [(y,sorted(buttons,key=lambda p:p[0])[0][1]) for y,buttons in sorted(by_y.items())
                if len(buttons)==3]

    def expand_visible(self):
        # In Happ 4.7.2 a collapsed subscription has a tall, right-facing chevron.
        for _ in range(20):
            folded=None
            self.capture()
            for y,_ in self.headers():
                mid=y+10
                ink=[]
                for dy in range(-8,9):
                    bg=self.pixels(self.left+9,mid+dy,1,1)[0]
                    for dx in range(14,30):
                        rgb=self.pixels(self.left+dx,mid+dy,1,1)[0]
                        if max(abs(a-b) for a,b in zip(rgb,bg))>20:
                            ink.append((dx,dy))
                if ink:
                    xs,ys=zip(*ink)
                    if 3<=max(xs)-min(xs)<=6 and 7<=max(ys)-min(ys)<=10:
                        folded=mid
                        break
            if folded is None: return
            click(self.win,self.left+18,folded)
            time.sleep(.5)
        raise ValueError("Не удалось развернуть все подписки в окне Happ.")

    def rows(self):
        # Each native server delegate ends in an eight-pixel right chevron.
        # This also finds virtualized rows absent from the accessibility tree.
        rows=[]
        strokes=[]
        x=self.right-25
        for y in range(self.top,self.height):
            start=(y*self.width+x)*3
            bg=self.buf[start-12:start-9]
            ink=[dx for dx in range(-1,8) if self.buf[start+dx*3:start+dx*3+3]!=bg]
            if ink:
                strokes.append((y,ink))
                continue
            if 7<=len(strokes)<=10:
                mid=strokes[len(strokes)//2][1]
                if max(mid)>=max(strokes[0][1])+2 and max(mid)>=max(strokes[-1][1])+2:
                    top=strokes[0][0]-20
                    if self.top<=top and top+47<=self.height:
                        rows.append(top)
            strokes.clear()
        return sorted(rows)

    def page(self,query,pos):
        if self.api.Text.get_text(self.search,0,-1)!=query:
            self.query(query)
        self.position(pos)
        self.capture()
        self.headers_cached=self.headers()
        items=[]
        for y,_ in self.headers_cached:
            items.append(self.item("profile",y-10,40))
        for y in self.rows():
            items.append(self.item("server",y,47))
        items.sort(key=lambda item:item["y"])
        scrollable=bool(self.scroll and self.rect(self.scroll)[2])
        return {"items":items,"scrollable":scrollable,"position":pos}

    def item(self,kind,y,h):
        w=min(self.right-self.left-90,320)
        img=self.image(self.left+4,y,w,h)
        return dict(kind=kind,y=y,image=img,key=hashlib.sha256(img.encode()).hexdigest())

    def chosen_header(self):
        tokens=re.findall(r"[^\W_]+",selected()["ServerName"])
        self.query(max(tokens,key=len,default=""))
        headers=self.headers()
        if len(headers)!=1:
            self.query("")
            raise ValueError("Не удалось однозначно определить подписку выбранного сервера.")
        return headers[0]


def changed_at():
    with sqlite3.connect(DB.as_uri()+"?mode=ro",uri=True) as db:
        return db.execute("select updated_at from subscriptions order by version desc limit 1").fetchone()


CATALOG = PREF.with_name("servers-v3.json")


def read_json(path, default):
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, ValueError):
        return default


def save_json(path, value):
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(value, f)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def revision():
    if not DB.is_file(): return ""
    value = changed_at()
    return value[0] if value else ""


def catalog():
    path = CATALOG if CATALOG.exists() else CATALOG.with_name("servers-v2.json")
    value = read_json(path, {})
    if not isinstance(value, dict) or not isinstance(value.get("rows"), list):
        return {}
    required = ("id","sub","name","host","port","pos")
    if any(not isinstance(r,dict) or not all(k in r for k in required) for r in value["rows"]):
        return {}
    return value


def public_list():
    data = catalog()
    current = status()
    rows = data.get("rows", [])
    current["total"] = len(rows)
    current["profiles"] = list(dict.fromkeys([r["sub"] for r in rows]+([current["subscription"]] if current["subscription"] else [])))
    current["profileImages"] = dict(data.get("profileImages",{}))
    if current["profile"]:
        current["profileImages"][current["default"]]=current["profile"]
    current["profileHints"] = {sub:next((r["name"] for r in rows if r["sub"]==sub),"") for sub in current["profiles"]}
    current["rows"] = [{k:r.get(k) for k in ("id","name","ms","tested")}
                       for r in rows if r["sub"] == current["default"]]
    current["stale"] = not rows or data.get("revision") != revision() or any(not r.get("nativeId") for r in rows)
    if data.get("method") != "happ":
        for r in current["rows"]:
            r.update(ms=None,tested=None)
    current["installed"] = True
    current["hasSavedList"] = bool(revision())
    current["id"] = selected()["ServerGuid"]
    return current


def report(message):
    print(json.dumps({"progress":message}), flush=True)


def search_word(name):
    return max(re.findall(r"[^\W_]+", name), key=len, default="")


def focus_row(view, y, wanted=None):
    before=selected()
    if not wanted or not click_visible(view.win,view.left+45,y+20):
        click(view.win,view.left+45,y+20)
    # QSettings can flush a new selection on the next Qt event-loop timer.
    for _ in range(16):
        time.sleep(.1)
        after=selected()
        if (after["Subscription"],after["ServerGuid"])!=(before["Subscription"],before["ServerGuid"]):
            return after
    view.capture()
    if (wanted and after["ServerGuid"]!=wanted) or view.pixels(view.left,y+20,1,1)==view.pixels(view.left+5,y+20,1,1):
        if click_visible(view.win,view.left+45,y+20):
            for _ in range(16):
                time.sleep(.1)
                after=selected()
                if after["ServerGuid"]!=before["ServerGuid"]: break
    return after


def bookmark(view, original):
    view.query(search_word(original["ServerName"]))
    view.capture()
    rows = view.rows()
    if not rows:
        headers = view.headers()
        if len(headers)==1:
            click(view.win,view.left+18,headers[0][0]+10)
            time.sleep(.5)
            view.capture()
            rows = view.rows()
    for y in rows:
        a = view.pixels(view.left,y+20,1,1)
        b = view.pixels(view.left+5,y+20,1,1)
        if a != b:
            return search_word(original["ServerName"]), y
    raise ValueError("Happ не показал выбранный сервер. Разверните подписку в списке Happ.")


def restore(view, mark, original, anchor=None):
    if selected()["ServerGuid"]==original["ServerGuid"]:
        return
    if anchor:
        view.query("")
        view.position(anchor["pos"])
        view.capture()
        if anchor["y"] in view.rows():
            if focus_row(view,anchor["y"],original["ServerGuid"])["ServerGuid"]==original["ServerGuid"]:
                return
    attempts=[(mark[0],0,mark[1])]
    if anchor: attempts.append(("",anchor["pos"],anchor["y"]))
    for query,pos,y in attempts:
        view.query(query)
        view.position(pos)
        view.expand_visible()
        for candidate in sorted(view.rows(),key=lambda row:abs(row-y)):
            if focus_row(view,candidate,original["ServerGuid"])["ServerGuid"]==original["ServerGuid"]:
                return
    raise ValueError("Happ изменил список. Проверьте выбранный сервер перед подключением.")


def inventory():
    if active():
        raise ValueError("Для чтения обновлённого списка один раз отключите Happ. Последующие замеры работают при подключённом Happ.")
    view = ServerView()
    original = selected()
    previous_query = view.api.Text.get_text(view.search,0,-1)
    if not original["ServerGuid"]:
        view.query("")
        view.expand_visible()
        candidates=view.rows()
        if not candidates:
            raise ValueError("В подписке нет доступных серверов. Проверьте ссылку подписки.")
        original=focus_row(view,candidates[0])
        if not original["ServerGuid"]:
            raise ValueError("Happ ещё загружает серверы. Повторите загрузку списка.")
    mark = bookmark(view, original)
    rows = {}
    profile_images = {}
    rev = revision()
    logs = run("journalctl","--user",f"_PID={view.root.get_process_id()}","-o","cat",
               "-g","^Server count [0-9]+$","-n","1").decode()
    counts = re.findall(r"^Server count (\d+)$", logs, re.M)
    expected = int(counts[-1]) if counts else 0
    try:
        view.query("")
        # Overlap adjacent screens even on short windows and large subscriptions.
        visible = max(2, (view.height-view.top)//48-2)
        step = min(15, max(.2, 80*visible/max(expected,48)))
        positions = [min(100, i*step) for i in range(math.ceil(100/step)+1)]
        for pos in positions:
            if active():
                raise ValueError("Happ подключился во время чтения списка. Повторите после отключения.")
            view.position(pos)
            view.expand_visible()
            headers=[(y,view.image(view.left+34,y-12,min(view.right-view.left-145,280),24))
                     for y,_ in view.headers()]
            for y in view.rows():
                conf = focus_row(view,y)
                nearby=[img for top,img in headers if top<y]
                if nearby: profile_images.setdefault(conf["Subscription"],nearby[-1])
                guid = conf["ServerGuid"]
                if guid and conf["ServerHost"] and conf["ServerPort"]:
                    rows[guid] = dict(id=guid, name=conf["ServerName"], host=conf["ServerHost"],
                                      port=conf["ServerPort"], nativeId=conf["Server"], sub=conf["Subscription"], pos=pos, y=y)
            report(f"Прочитано серверов · {len(rows)}")
            if not view.scroll or not view.rect(view.scroll)[2]:
                break
    finally:
        if not active():
            restore(view,mark,original,rows.get(original["ServerGuid"]))
            view.query(previous_query)
    if not rows:
        raise ValueError("Happ не показал серверов. Откройте подписку и повторите.")
    if rev!=revision():
        raise ValueError("Подписка изменилась во время чтения. Повторите проверку.")
    value = {"rows":list(rows.values()),"revision":rev,"profileImages":profile_images}
    old=catalog()
    if old.get("revision")==rev and old.get("method")=="happ":
        scores={r["id"]:r for r in old["rows"]}
        for row in value["rows"]:
            previous=scores.get(row["id"],{})
            if previous.get("nativeId")==row["nativeId"]:
                row.update(ms=previous.get("ms"),tested=previous.get("tested"))
        value["method"]="happ"
    save_json(CATALOG,value)
    return value


def native_ping(wanted, single=False, ids=None):
    view=ServerView()
    pid=str(view.root.get_process_id())
    cursor=json.loads(run("journalctl","--user","-n","1","-o","json"))["__CURSOR"]
    if single:
        button=next((n for n in view.root if n.get_role_name()=="button" and
                     view.rect(n)[0]>view.right and view.rect(n)[1]>view.height*.75 and
                     view.rect(n)[2]>100),None)
    else:
        view.query("")
        x,y,w,h=view.rect(view.search)
        buttons=[n for n in view.root if n.get_role_name()=="button" and
                 view.rect(n)[2:]==(20,20) and y<=view.rect(n)[1]<y+h and view.rect(n)[0]>x+w]
        button=min(buttons,key=lambda n:view.rect(n)[0]) if len(buttons)==2 else None
    if button is None or not button.do_action(0):
        raise ValueError("Кнопка проверки пинга в Happ недоступна.")
    if ids:
        print(json.dumps({"progress":f"Пинг Happ · 0 из {len(wanted)}","phase":"ping","sub":str(next(iter(wanted))[0])}),flush=True)
    results={}
    deadline=time.monotonic()+35
    while time.monotonic()<deadline:
        time.sleep(.45)
        proc=subprocess.run(["journalctl","--user","--after-cursor",cursor,"_PID="+pid,
                             "-g","^pingDone subscriptionId:","-o","json"],
                            capture_output=True,timeout=5,check=False)
        if proc.returncode not in (0,1):
            raise ValueError("Не удалось прочитать результаты проверки Happ.")
        for line in proc.stdout.splitlines():
            event=json.loads(line)
            cursor=event["__CURSOR"]
            match=re.fullmatch(r"pingDone subscriptionId:\s*(-?\d+)\s+serverId:\s*(-?\d+)\s+value:\s*(-?\d+)\s*",event["MESSAGE"])
            if match:
                sub,server,value=map(int,match.groups())
                if (sub,server) in wanted and (sub,server) not in results:
                    results[sub,server]=max(0,value)
                    deadline=time.monotonic()+35
                    if ids:
                        print(json.dumps({"progress":f"Пинг Happ · {len(results)} из {len(wanted)}",
                                          "sample":{"id":ids[sub,server],"ms":results[sub,server] or None,
                                                    "tested":int(time.time())}}),flush=True)
        if results.keys()==wanted:
            return results
    if not single and results:
        return results
    raise ValueError(f"Happ передал {len(results)} из {len(wanted)} результатов. Повторите проверку пинга.")


def load_inventory(reconnect=False,force=False):
    data = catalog()
    if force or not data.get("rows") or data.get("revision")!=revision() or any(not r.get("nativeId") for r in data["rows"]):
        report("Читаю серверы подписки…")
        resume = active()
        if resume and not reconnect:
            raise ValueError("Для чтения нового списка нужна короткая пауза соединения. Выберите проверку с переподключением.")
        if resume:
            set_connection(False)
        original = selected()["ServerGuid"]
        try:
            data = inventory()
        finally:
            if resume:
                if selected()["ServerGuid"]!=original:
                    raise ValueError("Проверьте сервер Happ перед повторным подключением.")
                set_connection(True)
    return data


def clear_legacy_scores(data):
    if data.get("method") != "happ":
        for row in data["rows"]:
            row.update(ms=None,tested=None)
        data["method"]="happ"


async def ping_many(reconnect=False):
    data=load_inventory(reconnect)
    sub = pinned().get("id",selected()["Subscription"])
    rows = [r for r in data["rows"] if r["sub"]==sub]
    if not rows:
        raise ValueError("В подключении по умолчанию нет серверов.")
    wanted={(int(r["sub"]),int(r["nativeId"])) for r in rows}
    clear_legacy_scores(data)
    results=native_ping(wanted,ids={(int(r["sub"]),int(r["nativeId"])):r["id"] for r in rows})
    for row in rows:
        key=(int(row["sub"]),int(row["nativeId"]))
        row["ms"]=results.get(key) or None
        row["tested"]=int(time.time()) if key in results else None
    data["method"]="happ"
    if data["revision"]!=revision():
        raise ValueError("Подписка обновилась во время замера. Запустите проверку ещё раз.")
    save_json(CATALOG,data)
    if len(results)<len(wanted):
        return {**public_list(),"message":f"Happ передал {len(results)} из {len(wanted)} результатов. Повторите проверку пинга."}
    return {**public_list(), "message":f"Ответили {sum(r['ms'] is not None for r in rows)} из {len(rows)}"}


def select_known(guid):
    data = catalog()
    if data.get("revision")!=revision():
        raise ValueError("Список изменился. Нажмите «Проверить все серверы».")
    row = next((r for r in data.get("rows",[]) if r["id"]==guid),None)
    if not row: raise ValueError("Сервер исчез из списка.")
    if row["id"]==selected()["ServerGuid"]: return public_list()
    if active(): raise ValueError("Перед сменой сервера отключите Happ.")
    v = ServerView()
    original = selected()
    mark = bookmark(v,original)
    matched = False
    try:
        # Use the stored position first. Verify the GUID after every selection.
        v.query("")
        v.position(row["pos"])
        v.capture()
        candidates = v.rows()
        for y in sorted(candidates,key=lambda y:abs(y-row.get("y",y))):
            if focus_row(v,y,guid)["ServerGuid"]==guid:
                matched=True
                break
        if not matched:
            v.query(search_word(row["name"]))
            v.capture()
            for y in v.rows():
                if focus_row(v,y,guid)["ServerGuid"]==guid:
                    matched=True
                    break
        if not matched: raise ValueError("Сервер переместился. Обновите список подписки.")
    finally:
        if not matched: restore(v,mark,original)
        v.query("")
    return public_list()


def set_connection(wanted):
    if active()!=wanted:
        ensure()
        run(APP,"happ://connect" if wanted else "happ://disconnect")
        for _ in range(40):
            time.sleep(.25)
            if active()==wanted: break
        else: raise ValueError("Happ не подтвердил изменение состояния соединения.")


def switch_server(guid):
    was_active = active()
    original = selected()
    if original["ServerGuid"] == guid:
        return public_list()
    if not was_active:
        return select_known(guid)
    data = catalog()
    if not any(row["id"]==guid for row in data.get("rows",[])):
        raise ValueError("Сервер исчез из списка.")
    if data.get("revision")!=revision():
        raise ValueError("Подписка изменилась. Отключите Happ и перечитайте список серверов.")
    set_connection(False)
    try:
        select_known(guid)
        set_connection(True)
        return public_list()
    except Exception as exc:
        try:
            if selected()["ServerGuid"] != original["ServerGuid"]:
                select_known(original["ServerGuid"])
            set_connection(True)
        except Exception:
            raise ValueError("Переключение не удалось. Проверьте выбранный сервер и состояние Happ.") from exc
        raise ValueError("Переключение не удалось. Восстановлено предыдущее подключение.") from exc


def execute(action,p):
    if action=="power-stop":
        # The Decky backend also has the process name Happ, but runs as root.
        target=["-u",str(os.getuid()),"-x","Happ"]
        if subprocess.run(["pgrep",*target],stdout=subprocess.DEVNULL).returncode==0:
            try:
                if active():
                    run(APP,"happ://disconnect")
                    for _ in range(32):
                        if not active(): break
                        time.sleep(.25)
            finally:
                subprocess.run(["systemctl","--user","stop","happ-decky-session.service"],
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=20)
                for sig in ("TERM","KILL"):
                    subprocess.run(["pkill","-"+sig,*target],stdout=subprocess.DEVNULL)
                    for _ in range(12):
                        if subprocess.run(["pgrep",*target],stdout=subprocess.DEVNULL).returncode==1:
                            return {"stopped":True}
                        time.sleep(.15)
                raise ValueError("Не удалось остановить приложение Happ.")
        return {"stopped":True}
    if not os.access(APP,os.X_OK):
        if action in ("status","list"): return {"installed":False,"rows":[]}
        raise ValueError("Сначала установите Happ.")
    if action=="power-start":
        ensure()
        if p.get("reconnect") is True:
            set_connection(True)
        return {"started":True}
    if action=="register":
        launcher=HOME/".local/share/applications/Happ.desktop"
        launcher.parent.mkdir(parents=True,exist_ok=True)
        try:
            with launcher.open("x") as writer:
                writer.write("[Desktop Entry]\nType=Application\nName=Happ\nExec=/opt/happ/bin/Happ %u\nCategories=Network;\nTerminal=false\n")
        except FileExistsError:
            pass
        return {"installed":True}
    if action=="add":
        link=str(p.get("url","")).strip()
        if len(link)>8192 or any(ch.isspace() for ch in link):
            raise ValueError("Проверьте ссылку подписки.")
        if urlsplit(link).scheme=="https" and urlsplit(link).hostname:
            link="happ://add/"+link
        elif not re.match(r"^happ://(?:crypt[2-5]?/|add/https://).+",link):
            raise ValueError("Вставьте HTTPS-ссылку подписки или ссылку Happ.")
        ensure()
        before=revision()
        run(APP,link)
        for _ in range(32):
            time.sleep(.35)
            if revision()!=before:
                return {"rescan":not active(),"message":"Подписка добавлена."}
        return {"error":"Happ ещё не подтвердил импорт. Проверьте ссылку и доступность подписки."}
    if action=="default":
        sub=p.get("sub")
        if not sub or (sub!=selected()["Subscription"] and not any(r["sub"]==sub for r in catalog().get("rows",[]))):
            raise ValueError("Подключение отсутствует в списке.")
        save_json(PREF,{"id":sub})
        return public_list()
    if action=="list": return public_list()
    if action=="scan":
        load_inventory(p.get("reconnect") is True,force=True)
        return {**public_list(),"message":"Список подписок обновлён."}
    if action=="all": return asyncio.run(ping_many(p.get("reconnect") is True))
    if action=="choose": return switch_server(p.get("id",""))
    if action=="status":
        return status()
    conf=selected()
    if action in ("connect","ping","refresh") and conf["Subscription"]!=pinned().get("id",conf["Subscription"]):
        raise ValueError("Выберите сервер подключения по умолчанию или назначьте текущее подключение.")
    if action=="ping":
        if not conf["Server"] or not conf["Subscription"]:
            raise ValueError("Сначала выберите сервер Happ.")
        key=(int(conf["Subscription"]),int(conf["Server"]))
        value=native_ping({key},single=True)[key]
        data=catalog()
        sample=dict(id=conf["ServerGuid"],ms=value or None,tested=int(time.time()))
        if data.get("rows") and data.get("revision")==revision():
            for row in data["rows"]:
                if row["id"]==conf["ServerGuid"]:
                    clear_legacy_scores(data)
                    row.update(sample)
                    save_json(CATALOG,data)
                    break
        return {"sample":sample,"message":f"Пинг Happ: {value} мс" if value else "Пинг Happ: нет ответа."}
    if action in ("connect","disconnect"):
        set_connection(action=="connect")
        return status()
    v=ServerView()
    if action in ("browse","select"):
        query=str(p.get("query",""))[:160]
        pos=max(0,min(100,float(p.get("position",0))))
        page=v.page(query,pos)
        if action=="browse": return page
        item=next((i for i in page["items"] if i["key"]==p.get("key") and i["y"]==p.get("y")),None)
        if not item: raise ValueError("Список изменился. Обновите список и выберите сервер ещё раз.")
        if item["kind"]=="server" and active(): raise ValueError("Отключите Happ перед сменой сервера.")
        click(v.win,v.left+18,item["y"]+20)
        time.sleep(.55)
        if item["kind"]=="profile": return v.page(query,pos)
        return status()
    if action=="pin":
        y,_=v.chosen_header()
        v.capture()
        img=v.item("profile",y-10,40)["image"]
        save_json(PREF,{"id":conf["Subscription"],"image":img})
        v.query("")
        return status()
    if action=="refresh":
        _,button=v.chosen_header()
        before=changed_at()
        button.do_action(0)
        try:
            for _ in range(55):
                time.sleep(.3)
                if changed_at()!=before: return {"message":"Happ обновил подписку."}
            raise ValueError("Обновление запрошено. Happ не подтвердил сохранение подписки.")
        finally: v.query("")
    raise ValueError("Неизвестная команда.")


if __name__=="__main__":
    try:
        action,payload=json.load(sys.stdin)
        result=execute(action,payload)
    except subprocess.TimeoutExpired:
        result={"error":"Окно Happ не ответило вовремя. Повторите действие."}
    except (sqlite3.DatabaseError, configparser.Error):
        result={"error":"Не удалось прочитать настройки Happ. Откройте приложение и проверьте подписку."}
    except FileNotFoundError:
        result={"error":"На Deck отсутствует Happ или одна из программ для управления его окном."}
    except ValueError as exc:
        result={"error":str(exc)}
    except Exception:
        result={"error":"Не удалось выполнить действие. Проверьте Happ и его окно Servers."}
    print(json.dumps(result), flush=True)
