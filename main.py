import asyncio
import hashlib
import subprocess
import tempfile
import json
import os
import pwd
from pathlib import Path


PACKAGE_URL = "https://github.com/Happ-proxy/happ-desktop/releases/download/4.7.2/Happ.linux.x64.pkg.tar.zst"
PACKAGE_SHA256 = "452677d8503fc3fcf97bf3af791de5738513c44589d7e115fefb584bda3e817d"


def install_happ(progress):
    target = Path("/opt/happ")
    unit = Path("/etc/systemd/system/happd.service")
    if os.access(target / "bin/Happ", os.X_OK):
        return
    if os.geteuid() != 0:
        raise ValueError("Для установки службы Happ переустановите пакет плагина с разрешением root в Decky.")
    if os.path.lexists(target) or os.path.lexists(unit):
        raise ValueError("Обнаружена незавершённая установка Happ. Проверьте /opt/happ и службу happd в режиме рабочего стола.")
    with tempfile.TemporaryDirectory(prefix=".happ-deck-", dir="/opt") as tmp:
        stage = Path(tmp)
        pkg = stage / "happ.pkg"
        progress("Загружаю Happ 4.7.2 · 85 МБ…")
        subprocess.run(["/usr/bin/curl","--disable","--fail","--silent","--show-error",
                        "--location","--proto","=https","--proto-redir","=https",
                        "--connect-timeout","12","--max-time","240","--retry","1",
                        "--output",str(pkg),PACKAGE_URL],check=True,timeout=500,
                       env={"PATH":"/usr/bin:/bin"},stderr=subprocess.DEVNULL)
        progress("Проверяю и распаковываю пакет…")
        with pkg.open("rb") as reader:
            digest = hashlib.sha256()
            for block in iter(lambda: reader.read(1024*1024), b""):
                digest.update(block)
        if digest.hexdigest() != PACKAGE_SHA256:
            raise ValueError("Контрольная сумма пакета не совпала. Повторите загрузку.")
        subprocess.run(["/usr/bin/bsdtar","--no-same-owner","--no-same-permissions",
                        "-xf",str(pkg),"-C",str(stage),"opt/happ","etc/systemd/system/happd.service"],
                       check=True,timeout=120,umask=0o022)
        tree = stage/"opt/happ"
        if not all(os.access(tree/path,os.X_OK) for path in ("bin/Happ","bin/happd","bin/core/xray")):
            raise ValueError("В пакете отсутствуют файлы Happ.")
        progress("Запускаю службу Happ…")
        tree.rename(target)
        created = False
        try:
            with unit.open("xb") as writer:
                created = True
                writer.write((stage/"etc/systemd/system/happd.service").read_bytes())
            subprocess.run(["/usr/bin/systemctl","daemon-reload"],check=True,timeout=30)
            subprocess.run(["/usr/bin/systemctl","enable","--now","happd.service"],check=True,timeout=45)
            subprocess.run(["/usr/bin/systemctl","is-active","--quiet","happd.service"],check=True,timeout=10)
        except Exception:
            if created:
                subprocess.run(["/usr/bin/systemctl","disable","--now","happd.service"],timeout=45)
                unit.unlink()
                subprocess.run(["/usr/bin/systemctl","daemon-reload"],timeout=30)
            target.rename(tree)
            raise


POWER_DISABLED = Path("/var/lib/decky-happ/disabled")
HAPP_UNIT = Path("/etc/systemd/system/happd.service")


def service_power(enabled):
    if HAPP_UNIT.is_file():
        subprocess.run(["/usr/bin/systemctl", "enable" if enabled else "disable",
                        "--now", "happd.service"], check=True, timeout=60)


class Plugin:
    async def _main(self):
        self.lock = asyncio.Lock()
        self.job = None
        self.phase = ""
        self.sub = ""
        self.samples = {}
        self.progress = ""
        self.result = {}
        self.enabled = not POWER_DISABLED.exists()
        self.power_error = ""
        if not self.enabled:
            await self._set_power(False)

    async def _set_power(self, enabled):
        async with self.lock:
            if enabled and self.enabled and not self.power_error:
                return self._power_state()
            self.power_error = ""
            try:
                if not enabled:
                    POWER_DISABLED.parent.mkdir(mode=0o755, exist_ok=True)
                    was_enabled = self.enabled
                    self.enabled = False
                    if self.job is not None:
                        await self.job
                    if was_enabled:
                        state = await self._worker("status", {})
                        with tempfile.NamedTemporaryFile(dir=POWER_DISABLED.parent, delete=False) as flag:
                            flag.write(b"reconnect" if state.get("connected") else b"off")
                        os.replace(flag.name, POWER_DISABLED)
                    try:
                        result = await self._worker("power-stop", {})
                    finally:
                        await asyncio.to_thread(service_power, False)
                    if result.get("error"):
                        raise RuntimeError(result["error"])
                    self.job = None
                    self.result, self.samples = {}, {}
                    self.phase = self.progress = self.sub = ""
                else:
                    await asyncio.to_thread(service_power, True)
                    if os.access("/opt/happ/bin/Happ", os.X_OK):
                        reconnect = POWER_DISABLED.exists() and POWER_DISABLED.read_bytes()==b"reconnect"
                        result = await self._worker("power-start", {"reconnect":reconnect})
                        if result.get("error"):
                            raise RuntimeError(result["error"])
                    POWER_DISABLED.unlink(missing_ok=True)
                    self.enabled = True
            except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
                self.power_error = str(exc)
                if enabled and not self.enabled:
                    try:
                        await self._worker("power-stop", {})
                    finally:
                        try:
                            await asyncio.to_thread(service_power, False)
                        except (OSError,subprocess.SubprocessError) as rollback:
                            self.power_error += " / " + str(rollback)
            return self._power_state()

    def _power_state(self):
        return {"enabled": self.enabled, "error": self.power_error}

    async def _worker(self, action, payload):
        account = pwd.getpwnam("deck")
        runtime = f"/run/user/{account.pw_uid}"
        env = dict(HOME=account.pw_dir, USER="deck", PATH="/usr/bin:/bin",
                   LANG="C.UTF-8", DISPLAY=":0", XDG_RUNTIME_DIR=runtime,
                   DBUS_SESSION_BUS_ADDRESS=f"unix:path={runtime}/bus")
        args = ["/usr/bin/python", str(Path(__file__).with_name("control.py"))]
        if os.geteuid() == 0:
            args = ["/usr/bin/runuser", "-u", "deck", "--", *args]
        child = await asyncio.create_subprocess_exec(
            *args, env=env, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL, limit=4*1024*1024)
        try:
            child.stdin.write(json.dumps([action,payload]).encode())
            await child.stdin.drain()
            child.stdin.close()
            result = {}
            while True:
                line = await asyncio.wait_for(child.stdout.readline(), 55)
                if not line:
                    break
                message = json.loads(line)
                if "progress" in message:
                    self.progress = message["progress"]
                    if "phase" in message:
                        self.phase = message["phase"]
                        self.sub = message["sub"]
                    if "sample" in message:
                        sample=message["sample"]
                        self.samples[sample["id"]]=sample
                else:
                    result = message
            await child.wait()
            return result or {"error":"Модуль Happ завершился без ответа."}
        except (ValueError, asyncio.TimeoutError):
            return {"error":"Happ не ответил вовремя. Проверьте его состояние перед повторной попыткой."}
        finally:
            if child.returncode is None:
                child.terminate()
                await child.wait()

    async def _install(self):
        try:
            await asyncio.to_thread(install_happ, lambda message:setattr(self,"progress",message))
            registered = await self._worker("register",{})
            self.result = {"message":"Happ установлен." if not registered.get("error") else "Happ установлен. Добавьте подписку в панели Decky."}
        except ValueError as exc:
            self.result = {"error":str(exc)}
        except subprocess.CalledProcessError as exc:
            self.result = {"error":"Не удалось скачать пакет Happ. Проверьте интернет и повторите." if exc.cmd[0]=="/usr/bin/curl" else "Не удалось распаковать Happ или запустить его службу."}
        except (OSError,subprocess.TimeoutExpired):
            self.result = {"error":"Установка прервана. Проверьте свободное место и доступ к /opt."}

    async def _measure(self, action, payload):
        try:
            self.result = await self._worker(action, payload)
        except (OSError, RuntimeError):
            self.result = {"error":"Не удалось запустить проверку серверов."}

    async def _unload(self):
        if self.job and not self.job.done():
            await self.job

    async def command(self, action, payload):
        if action == "power":
            async with self.lock:
                return self._power_state()
        if action == "set-power" and type(payload.get("enabled")) is bool:
            return await self._set_power(payload["enabled"])
        if not self.enabled:
            return {"error": "Happ выключен."}
        if action == "poll":
            return {"running":self.job is not None and not self.job.done(),
                    "progress":self.progress,"phase":self.phase,"sub":self.sub,
                    "samples":dict(self.samples),"result":{} if payload.get("quiet") else self.result}
        if action in ("list","status"):
            return await self._worker(action,payload)
        async with self.lock:
            if not self.enabled:
                return {"error":"Happ выключен."}
            running = self.job is not None and not self.job.done()
            if action in ("all","install","scan"):
                if running:
                    return {"running":True,"progress":self.progress,"phase":self.phase}
                self.result = {}
                self.samples = {}
                self.sub = ""
                self.phase = "prepare"
                self.progress = "Начинаю установку…" if action=="install" else "Читаю список…"
                self.job = asyncio.create_task(self._install() if action=="install" else self._measure(action,payload))
                return {"running":True,"progress":self.progress,"phase":self.phase}
            if running and self.phase != "ping":
                return {"error":"Happ ещё читает список подписки. Выбор станет доступен при начале замера."}
            if running and action in ("add","refresh"):
                return {"error":"Дождитесь окончания замера перед изменением списка серверов."}
            if running and action=="ping":
                return {"message":"Результат выбранного сервера появится в текущей проверке."}
            return await self._worker(action,payload)
