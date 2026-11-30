# Happ for Steam Deck

English · [Русский](README.ru.md)

**Happ** is a Decky Loader plugin for Happ Proxy Utility in Steam Deck Gaming Mode. Open the SteamOS Quick Access Menu to pick a proxy server, connect, import a subscription, or compare server latency while a ping test is still running.

| Connection controls | Live ping results | Subscriptions |
|:---:|:---:|:---:|
| [![Current server, connection status and ping controls in Decky](docs/images/en-servers.png)](docs/images/en-servers.png) | [![Live Happ latency results in Steam Deck Gaming Mode](docs/images/en-ping.png)](docs/images/en-ping.png) | [![Choosing the default Happ subscription on Steam Deck](docs/images/en-subscriptions.png)](docs/images/en-subscriptions.png) |

Captured in Decky on a Steam Deck. Subscription names, servers and measurements shown here are demo data.

The screenshots show version 1.6.0. The panel was renamed from Happ Deck to Happ in 1.6.1.

## Install on Steam Deck

1. Install [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader) and save **decky-happ-1.6.1.zip** to Downloads. Download the installer from [GitHub Releases](https://github.com/wyaredaze/decky-happ/releases).
2. In Gaming Mode press **…** → **Decky** → **Settings** → **Developer** → **Install Plugin from ZIP**. Select the installer. If Developer is hidden, enable developer mode in Decky settings.
3. Open **Happ**. If Happ is missing, select **Install Happ**. The installer downloads the [official Happ 4.7.2 package](https://github.com/Happ-proxy/happ-desktop/releases/tag/4.7.2), verifies its SHA-256 and starts the happd service. Installing the system service requires Decky root permission. Normal Happ commands run as the deck user.

Use the same ZIP installer menu to update. Bring your own server subscription. Tested on Steam Deck with Decky Loader 3.3.1 and Happ 4.7.2. The server list integration depends on that Happ window version.

## Connect and manage subscriptions

- **Add a subscription.** Paste an HTTPS subscription URL or a supported Happ link on first launch or under **Subscriptions**, then select **Add subscription**. A confirmed import loads the server list automatically when disconnected. Reading a changed list while connected can briefly interrupt the connection; the button indicates when a reconnect is required.
- **Switch providers or profiles.** Select a subscription under **Subscriptions**. A check mark identifies the default. Choose one of its servers under **Servers** and select **Connect**. Choosing another server while connected reconnects Happ to that server.
- **Find a low-latency server.** Select **Ping all**. Happ runs the test itself. With **Latency ↑** selected, responding servers move up as measurements arrive. *Pending* means Happ has yet to report; *No response* means the test ended without a successful reply. You can select and connect to a server before the batch finishes.
- **Test the current connection.** Select **Test ping** beside **Connect** or **Disconnect**. The reading appears beside the current server status.
- **Change language.** Under **Subscriptions**, select **Language · Русский** to switch to Russian or **Язык · English** to return. The switch is also available during setup. On first launch the plugin follows the Steam UI locale, using Russian for ru and English otherwise. An explicit selection is saved locally. Provider-supplied server names keep their original spelling.

## When controls are available

| State | Available | Waiting |
|---|---|---|
| Single ping, connect, switch, import or refresh in progress | Tabs, language, search, sorting and showing more rows | Another command that changes or queries Happ through its window waits for the first command to finish. |
| Reading a changed subscription list | Navigation and previously loaded data | Connecting and selecting a server wait while the plugin reads Happ’s rows and restores its selection. |
| Batch ping is collecting results | Live readings, server selection, connect/disconnect and navigation | A duplicate test, import or refresh waits for the batch to finish. The batch already includes the single-server measurement. |
| Default subscription differs from the selected server, or the list is stale | Browsing; disconnecting an active connection | Choose a server from the default subscription to connect. Reload stale server data before selecting a row. |

**Where to change the behavior.** In [dist/index.js](dist/index.js), `localControls` lists the controls that operate during a foreground command. `disabledControl` and the button conditions apply `busy`, `preparing`, `live`, `data.stale` and subscription selection. The `sync` loop delivers progress while commands run. In [main.py](main.py), `Plugin.command` serves `poll/list/status` independently, serializes mutations with `self.lock` and checks the background job phase. Update the UI and backend gates together. [control.py](control.py) verifies server identity, list freshness and Happ’s actual connection state.

## Test a change

From the project root:

```sh
node tests/panel.mjs
python3 tests/commands.py
```

The panel test exercises control availability, sorting, search, partial results, import and language switching. The command test covers serialization, background phases and independent status reads. On hardware, start **Ping all** and select another server after the first reading. The batch should continue. Also check that the tabs respond during a single ping.

## Troubleshooting

- **Empty list:** check the subscription URL and default subscription. If the import succeeded and the list has changed, reload the server list under **Subscriptions**.
- **Different numbers from terminal ping:** the plugin displays Happ’s native result. Happ’s test method and the current network route affect latency.
- **Happ installed but its window cannot be controlled:** check for version 4.7.2 under `/opt/happ`. The integration uses the Servers window, AT-SPI, X11 and the user systemd journal.
