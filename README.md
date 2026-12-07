# Auto Points of Duty

Auto Points of Duty is a World of Tanks mod that collects earned **Tour Missions** rewards in the Garage. It claims available Points of Duty and Industrial Resource without opening the clan screen.

[Download the latest release](https://github.com/ImMesya/AutoPointsOfDuty/releases/latest)

## Install

Tested with **World of Tanks EU 2.4.2.1** on Steam. You need to be in a clan with Tour Missions enabled.

1. Close World of Tanks.
2. Download the `.wotmod` file from the [latest release](https://github.com/ImMesya/AutoPointsOfDuty/releases/latest).
3. Copy it to `mods/<game version>/` inside your World of Tanks installation. For the tested client, use `mods/2.4.2.1/`.
4. Start World of Tanks and enter the Garage. After the first successful check, look for **Tour Missions auto-claim enabled** in the Notification Center.

When updating, replace the previous `autopointsofduty.collector_*.wotmod` file. To uninstall, remove that file while the game is closed.

## How it works

- Checks for rewards when you enter the Garage, return from battle, or receive an update that a Tour Mission reward is ready.
- Checks again every 45 seconds in the Garage and prioritizes any unclaimed rewards from the previous cycle.
- Uses the game's request queue for status checks and claims. The activation message appears once per connection.

## In-game screenshots

**Tour Missions and reward progress**

![Three Tour Missions with their daily progress and reward amounts. The first mission shows Reward Received.](docs/images/tour-missions.png)

**Activation message in the Notification Center**

![Tour Missions auto-claim enabled with a blue information icon.](docs/images/activation-notification.png)

**Tour Missions card in the clan overview**

![The Tour Missions card shows the daily timer and mission progress.](docs/images/tour-missions-card.png)

## Troubleshooting

If the activation message does not appear, check that the `.wotmod` is in the folder for your current game version and that your clan has access to Tour Missions. In `game.log` or `python.log`, look for `[AutoPointsOfDuty]` entries. When reporting an issue, include your client version, region, and the relevant log lines.

## Build from source

Run the build with CPython 2.7. The game client requires Python 2.7 bytecode. Players can install the release package directly.

```sh
python2.7 build.py
```

On Windows, use `py -2.7 build.py` if Python 2.7 is registered with the Python Launcher. The script creates `autopointsofduty.collector_<version>.wotmod` in the repository root and uses only the Python standard library.

## License

This project is released under the [MIT License](LICENSE). World of Tanks and the game visuals in the screenshots belong to their respective owners.
