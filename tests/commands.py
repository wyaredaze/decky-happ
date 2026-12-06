"""Exercise command admission with controlled workers, without touching a real tunnel."""
import asyncio
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import Plugin
import control


class Commands(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.plugin = Plugin()
        await self.plugin._main()
        self.release = asyncio.Event()
        self.calls = []

        async def worker(action, payload):
            self.calls.append(action)
            if action in ("all", "scan", "choose"):
                await self.release.wait()
            return {"action":action}

        self.plugin._worker = worker

    async def test_power_cycle_survives_reload(self):
        with tempfile.TemporaryDirectory() as tmp, patch("main.POWER_DISABLED",Path(tmp)/"disabled"), patch("main.service_power") as service:
            p=self.plugin
            p._worker=AsyncMock(return_value={"stopped":True})
            self.assertEqual(await p.command("set-power",{"enabled":False}),{"enabled":False,"error":""})
            for action in ("list","status","poll","scan","connect","ping","install","all"):
                self.assertIn("error",await p.command(action,{}))
            p._worker.assert_awaited_once_with("power-stop",{})
            (Path(tmp)/"disabled").write_bytes(b"reconnect")  # Legacy 1.7.0 marker
            fresh=Plugin()
            fresh._worker=AsyncMock(return_value={"stopped":True})
            await fresh._main()
            self.assertFalse((await fresh.command("power",{}))["enabled"])
            with patch("main.os.access",return_value=True):
                self.assertTrue((await fresh.command("set-power",{"enabled":True}))["enabled"])
            fresh._worker.assert_awaited_with("power-start",{})
            service.assert_called_with(True)
            self.assertFalse((Path(tmp)/"disabled").exists())

    def test_power_start_never_requests_a_tunnel(self):
        with patch.object(control.os,"access",return_value=True), patch.object(control,"ensure") as start, patch.object(control,"set_connection") as connect:
            self.assertTrue(control.execute("power-start",{"reconnect":True})["started"])
            start.assert_called_once()
            connect.assert_not_called()

    async def test_background_phases(self):
        p = self.plugin
        await p.command("all", {})
        original = p.job
        for action in ("connect", "disconnect", "default", "add", "refresh", "ping"):
            self.assertIn("error", await p.command(action, {}))
        for action in ("status", "list", "poll", "all", "scan"):
            self.assertNotIn("error", await p.command(action, {}))
        self.assertIs(p.job, original)
        p.phase = "ping"
        for action in ("connect", "disconnect", "default"):
            self.assertEqual((await p.command(action, {}))["action"], action)
        for action in ("add", "refresh"):
            self.assertIn("error", await p.command(action, {}))
        self.assertIn("message", await p.command("ping", {}))
        self.release.set()
        await original
        self.assertFalse((await p.command("poll", {}))["running"])

    async def test_foreground_serialization(self):
        p = self.plugin
        first = asyncio.create_task(p.command("choose", {}))
        await asyncio.sleep(0)
        next_action = asyncio.create_task(p.command("connect", {}))
        await asyncio.sleep(0)
        self.assertNotIn("connect", self.calls)
        for action in ("poll", "status", "list"):
            await asyncio.wait_for(p.command(action, {}), 1)
        self.release.set()
        await asyncio.gather(first, next_action)
        self.assertEqual(self.calls[-1], "connect")


class PingResults(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(id=str(n),nativeId=str(n),sub="1",ms=9,tested=1) for n in (1,2)]
        self.data=dict(rows=self.rows,revision="same")
        self.conf=dict(Server="1",Subscription="1",ServerGuid="1")
        for name,value in (("catalog",self.data),("revision","same"),("selected",self.conf),
                           ("pinned",{}),("public_list",{}),("load_inventory",self.data)):
            mocked=patch.object(control,name,return_value=value)
            mocked.start()
            self.addCleanup(mocked.stop)

    def test_first_native_ping_replaces_only_verified_scores(self):
        with patch.object(control.os,"access",return_value=True), patch.object(control,"native_ping",return_value={(1,1):42}), patch.object(control,"save_json") as save:
            result=control.execute("ping",{})
        self.assertEqual(result["sample"]["ms"],42)
        self.assertEqual(self.data["method"],"happ")
        self.assertEqual([r["ms"] for r in self.rows],[42,None])
        save.assert_called_once()

    def test_partial_batch_keeps_received_sample(self):
        with patch.object(control,"native_ping",return_value={(1,2):15}), patch.object(control,"save_json") as save:
            result=asyncio.run(control.ping_many())
        self.assertIn("1 из 2",result["message"])
        self.assertEqual([r["ms"] for r in self.rows],[None,15])
        self.assertIsNone(self.rows[0]["tested"])
        save.assert_called_once()


if __name__ == "__main__":
    unittest.main()
