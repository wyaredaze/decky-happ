"""Exercise command admission with controlled workers, without touching a real tunnel."""
import asyncio
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import Plugin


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


if __name__ == "__main__":
    unittest.main()
