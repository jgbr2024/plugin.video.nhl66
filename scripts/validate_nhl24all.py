#!/usr/bin/env python3
import re
import xml.etree.ElementTree as ET
from pathlib import Path
import json
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]


def read(relative_path):
    return (ROOT / relative_path).read_text(encoding="utf-8")


def fail(message):
    print("FAIL:", message)
    raise SystemExit(1)


addon = ET.parse(ROOT / "addon.xml").getroot()
website = addon.find("./extension[@point='xbmc.addon.metadata']/website")
if website is None or website.text != "https://nhl24all.ir/":
    fail("addon.xml does not point to https://nhl24all.ir/")

consts = read("resources/lib/platforms/nhl66/consts.py")
run_service = read("resources/lib/run_service.py")
for expected in (
    "https://nhl24all.ir",
    "/api/v4/stateshot",
):
    if expected not in consts:
        fail("missing NHL24 All API setting: " + expected)

if "https://api.nhl24all.ir/api/get_cypher/espn" not in run_service:
    fail("ESPn cypher proxy is not pointed at NHL24 All")

source_text = "\n".join(
    path.read_text(encoding="utf-8", errors="replace")
    for directory in (ROOT / "resources",)
    for path in directory.rglob("*")
    if path.is_file() and path.suffix in {".py", ".xml"}
)
source_text += "\n" + read("addon.xml")
if re.search(r"nhl66[.]ir", source_text, re.IGNORECASE):
    fail("an old nhl66.ir reference remains")

try:
    request = Request(
        "https://nhl24all.ir/",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urlopen(request, timeout=15) as response:
        website = response.read().decode("utf-8")
except Exception as exc:
    fail("could not reach nhl24all.ir: " + str(exc))

match = re.search(r"\bvar\s+stateshot\s*=\s*(\{.*?\});", website, re.DOTALL)
if not match:
    fail("nhl24all.ir no longer embeds the stateshot")
stateshot = json.loads(match.group(1))
if not isinstance(stateshot.get("games"), list) or not isinstance(stateshot.get("media_events"), list):
    fail("embedded nhl24all.ir stateshot has invalid games or media events")
live_games = [game for game in stateshot["games"] if game.get("status") == "L"]
if not live_games:
    fail("nhl24all.ir stateshot contains no live games")

print("PASS: NHL24 All domains and stateshot endpoint are configured")
