# Happ for Steam Deck

English · [Русский](README.ru.md)

**Happ** is a Decky Loader plugin for Happ Proxy Utility in Steam Deck Gaming Mode. Open the SteamOS Quick Access Menu to pick a proxy server, connect, import a subscription, or compare server latency while a ping test is still running.

| Connection controls | Live ping results | Subscriptions |
|:---:|:---:|:---:|
| [![Current server, connection status and ping controls in Decky](docs/images/en-servers.png)](docs/images/en-servers.png) | [![Live Happ latency results in Steam Deck Gaming Mode](docs/images/en-ping.png)](docs/images/en-ping.png) | [![Choosing the default Happ subscription on Steam Deck](docs/images/en-subscriptions.png)](docs/images/en-subscriptions.png) |

Happ 1.6.1 in the Steam Deck Quick Access Menu. Subscription names, servers and measurements shown here are demo data.

## Install on Steam Deck

1. Install [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader) and save **decky-happ-1.6.3.zip** to Downloads. Download the installer from [GitHub Releases](https://github.com/wyaredaze/decky-happ/releases).
2. In Gaming Mode press **…** → **Decky** → **Settings** → **Developer** → **Install Plugin from ZIP**. Select the installer. If Developer is hidden, enable developer mode in Decky settings.
3. Open **Happ**. If Happ is missing, select **Install Happ**. The installer downloads the [official Happ 4.7.2 package](https://github.com/Happ-proxy/happ-desktop/releases/tag/4.7.2), verifies its SHA-256 and starts the happd service. Installing the system service requires Decky root permission. Normal Happ commands run as the deck user.

Use the same ZIP installer menu to update. Bring your own server subscription. Tested on Steam Deck with Decky Loader 3.3.1 and Happ 4.7.2. The server list integration depends on that Happ window version.

## Connect and manage subscriptions

- **Add a subscription.** Paste an HTTPS subscription URL or a supported Happ link on first launch or under **Subscriptions**, then select **Add subscription**. A confirmed import loads the server list automatically when disconnected. Reading a changed list while connected can briefly interrupt the connection; the button indicates when a reconnect is required.
- **Switch providers or profiles.** Select a subscription under **Subscriptions**. A check mark identifies the default. Choose one of its servers under **Servers** and select **Connect**. Choosing another server while connected reconnects Happ to that server.
- **Find a low-latency server.** Select **Ping all**. Happ runs the test itself. With **Latency ↑** selected, responding servers move up as measurements arrive. *Pending* means Happ has yet to report; *No response* means the test ended without a successful reply. You can select and connect to a server before the batch finishes.
- **Test the current connection.** Select **Test ping** beside **Connect** or **Disconnect**. The reading appears beside the current server status.
- **Change language.** Under **Subscriptions → Language**, select **Match Steam**, **Русский**, or **English**. A check mark shows the saved choice. Match Steam uses Russian for a Russian Steam locale and English otherwise. Select it again at any time to return to automatic language selection. The same options are available during setup.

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
