# Happ for Steam Deck

English · [Русский](README.ru.md)

**Happ** is a Decky Loader plugin for Happ Proxy Utility in Steam Deck Gaming Mode. Open the SteamOS Quick Access Menu to pick a proxy server, connect, import a subscription, or compare server latency while a ping test is still running.

| Connection controls | Live ping results | Subscriptions |
|:---:|:---:|:---:|
| [![Current server, connection status and ping controls in Decky](docs/images/en-servers.png)](docs/images/en-servers.png) | [![Live Happ latency results in Steam Deck Gaming Mode](docs/images/en-ping.png)](docs/images/en-ping.png) | [![Choosing the default Happ subscription on Steam Deck](docs/images/en-subscriptions.png)](docs/images/en-subscriptions.png) |

Happ 1.6.1 in the Steam Deck Quick Access Menu. Subscription names, servers and measurements shown here are demo data.

## Install on Steam Deck

1. Install [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader) and save **decky-happ-1.7.0.zip** to Downloads. Download the installer from [GitHub Releases](https://github.com/wyaredaze/decky-happ/releases).
2. In Gaming Mode press **…** → **Decky** → **Settings** → **Developer** → **Install Plugin from ZIP**. Select the installer. If Developer is hidden, enable developer mode in Decky settings.
3. Open **Happ**. If Happ is missing, select **Install Happ**. The installer downloads the [official Happ 4.7.2 package](https://github.com/Happ-proxy/happ-desktop/releases/tag/4.7.2), verifies its SHA-256 and starts the happd service. Installing the system service requires Decky root permission. Normal Happ commands run as the deck user.

Use the same ZIP installer menu to update. Bring your own server subscription. Tested on Steam Deck with Decky Loader 3.3.1 and Happ 4.7.2. The server list integration depends on that Happ window version.

## Connect for the first time

1. Open **Happ** in Decky. Paste the link from your provider into **Subscription URL** and select **Add subscription**. If your servers are already listed, go to the next step.
2. Under **Servers**, select a server from the list. Its name appears under **Current server**.
3. Select **Connect**. The status below the server name changes to **● Connected**. Select **Disconnect** to end the connection.

If you’re already connected, selecting another server immediately reconnects Happ to it.

## Turn Happ off

Turn off the **Happ** switch at the top of the panel. The controls below stay visible and are disabled. The plugin finishes the current operation, disconnects the VPN, stops the app and service, and disables the service at boot. The panel stops polling. Turn it back on to start the service and app. If the VPN was connected when you turned Happ off, it reconnects.

## Choose a server by latency

Under **Servers**, select **Ping all** and set the sort order to **Latency ↑**. Happ updates the list as replies arrive. A lower value in milliseconds means the server responded faster to this test.

- **Pending** means the test is still in progress for that server.
- **No response** means the server did not respond to this test.

As soon as you see a result you like, you can select that server and connect. To check just the current server, select **Test ping** beside the connection button.

## Manage subscriptions

| What you want to do | Where to go |
|---|---|
| Add another subscription | Under **Subscriptions → Subscription URL**, paste the link and select **Add subscription**. |
| Switch subscriptions | Under **Subscriptions**, select its name. A check mark identifies the default subscription. Then open **Servers** and select a server. |
| Refresh the server list | Under **Subscriptions**, select **Refresh subscription**. If connected, the button reads **Reconnect and refresh**. This briefly interrupts the connection. |

## Interface language

Under **Subscriptions → Language**, choose **Match Steam**, **Русский**, or **English**. By default, Happ follows Steam’s language. It displays Russian when Steam uses a Russian locale and English otherwise. Select **Match Steam** at any time to restore automatic selection.

## For developers

The Decky panel and its translations live in [dist/index.js](dist/index.js). The panel sends commands to [main.py](main.py). Subscription management, connection handling and ping tests live in [control.py](control.py). The X11 helpers for interacting with the Happ window live in [window.py](window.py).

From the repository root, run the panel and command-handler tests:

```sh
node tests/panel.mjs
python3 tests/commands.py
```

To try your changes on a Deck, build an installable ZIP from the same directory:

```sh
python3 - <<'PACKAGE'
from zipfile import ZipFile, ZIP_DEFLATED

files = ["plugin.json", "package.json", "main.py", "control.py", "window.py", "dist/index.js"]
with ZipFile("decky-happ-dev.zip", "w", ZIP_DEFLATED) as archive:
    for name in files:
        archive.write(name, "HappDeck/" + name)
PACKAGE
```

Install `decky-happ-dev.zip` through the Decky menu described above. To check live updates, start **Ping all** and select another server after the first reply. The list should continue to update.
