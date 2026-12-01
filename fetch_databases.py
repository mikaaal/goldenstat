#!/usr/bin/env python3
"""
Hämta databaserna från release db-latest till Docker-bygget.

Den vanliga nedladdningsadressen (releases/download/db-latest/<fil>) har gett
den förra versionen av en fil i över en minut efter en uppladdning, och
Railway börjar bygga några sekunder efter att importen pushat. Den gamla
filen är hel, så en kontroll av att filen är hel räcker inte.

Därför läses releasen via GitHubs API, som ger varje fils sha256 och svarar
med det som faktiskt ligger i releasen just nu. Filen hämtas via sitt id och
jämförs mot den summan. Det gäller oavsett vilken workflow som laddade upp
(nattimporten, DB Maintenance eller Cup Backlog Import).

Under en uppladdning med --clobber saknas filerna en stund, och då försöker
skriptet igen. Går det ändå inte avbryts bygget och den förra deployen ligger
kvar.

Om GitHubs API inte svarar (till exempel för att byggserverns IP-adress har
nått gränsen för anrop utan inloggning) hämtas filerna på det gamla sättet,
med en varning i bygget, så att en deploy inte stoppas bara av det.

Usage:
    python fetch_databases.py [målkatalog]      # standard: katalogen skriptet ligger i
"""
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from check_database import check

REPO = "mikaaal/goldenstat"
TAG = "db-latest"
DATABASES = ["goldenstat.db", "cups.db", "riksserien.db", "sommarserien.db"]
ATTEMPTS = 10
WAIT_SECONDS = 30

RELEASE_API = f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}"
DOWNLOAD_URL = f"https://github.com/{REPO}/releases/download/{TAG}/"


class ApiUnavailable(Exception):
    """GitHubs API svarar inte, eller nekar anropet."""


def _open(url: str, accept: str):
    request = urllib.request.Request(url, headers={
        "Accept": accept,
        "User-Agent": "goldenstat-docker-build",
    })
    return urllib.request.urlopen(request, timeout=300)


def release_assets() -> dict:
    """Releasens filer som {namn: asset} enligt API:t."""
    try:
        with _open(RELEASE_API, "application/vnd.github+json") as response:
            return {a["name"]: a for a in json.load(response)["assets"]}
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            raise ApiUnavailable(f"HTTP {e.code}, anropsgräns: "
                                 f"{e.headers.get('X-RateLimit-Remaining')} kvar") from e
        raise
    except urllib.error.URLError as e:
        raise ApiUnavailable(str(e)) from e


def download(url: str, dest: Path, accept: str = "application/octet-stream") -> str:
    """Hämta url till dest och returnera filens sha256."""
    part = dest.with_name(dest.name + ".part")
    digest = hashlib.sha256()
    with _open(url, accept) as response, open(part, "wb") as f:
        while chunk := response.read(1 << 20):
            f.write(chunk)
            digest.update(chunk)
    part.replace(dest)
    return digest.hexdigest()


def fetch_verified(name: str, assets: dict, target: Path) -> None:
    """Hämta en databas via API:t och kontrollera den mot releasens sha256."""
    asset = assets.get(name)
    if asset is None:
        raise RuntimeError("finns inte i releasen just nu")
    expected = (asset.get("digest") or "").removeprefix("sha256:")
    if not expected:
        raise RuntimeError("releasen anger ingen sha256")
    actual = download(asset["url"], target / name)
    if actual != expected:
        raise RuntimeError(f"sha256 {actual[:12]} stämmer inte med releasens {expected[:12]}")
    result = check(str(target / name))
    if result != "ok":
        raise RuntimeError(f"databasen är inte hel: {result}")
    print(f"{name}: ok, sha256 {expected[:12]}, uppladdad {asset.get('updated_at')}")


def fetch_unverified(name: str, target: Path) -> None:
    """Det gamla sättet: hämta via namnet och kontrollera bara att filen är hel."""
    download(DOWNLOAD_URL + name, target / name, accept="*/*")
    result = check(str(target / name))
    if result != "ok":
        raise RuntimeError(f"databasen är inte hel: {result}")
    print(f"{name}: ok, men VARNING: inte kontrollerad mot releasens sha256")


def main() -> int:
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    remaining = list(DATABASES)
    for attempt in range(1, ATTEMPTS + 1):
        try:
            assets = release_assets()
        except ApiUnavailable as e:
            print(f"VARNING: GitHubs API svarar inte ({e}), hämtar utan sha256-kontroll")
            assets = None

        for name in list(remaining):
            try:
                if assets is None:
                    fetch_unverified(name, target)
                else:
                    fetch_verified(name, assets, target)
                remaining.remove(name)
            except Exception as e:
                print(f"{name}: försök {attempt} misslyckades: {e}")

        if not remaining:
            return 0
        if attempt < ATTEMPTS:
            print(f"Väntar {WAIT_SECONDS} s på {', '.join(remaining)}")
            time.sleep(WAIT_SECONDS)

    print(f"Kunde inte hämta {', '.join(remaining)}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
