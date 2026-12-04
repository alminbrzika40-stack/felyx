"""
FELYX - Minecraft launcher u Pythonu (crno-bijeli glass dizajn)

Pokretanje:
    dupli klik na felyx_launcher.py (ili: python felyx_launcher.py)
Prvi put sam instalira biblioteke koje mu trebaju.

Login: offline (samo ime) ili Microsoft nalog (device code prijava, bez ikakvog podešavanja).
Igra, Java i loaderi se skidaju automatski. Nema instanci: izabereš verziju i za nju
Vanilla / Fabric / Forge / Quilt / NeoForge (tab Verzije ili pored Igraj) i igraš.
Podaci se cuvaju u:  <home>/.felyx  (svi svjetovi: <home>/.felyx/svjetovi; stari .lynx / .nyxora / .zentor / .bblauncher folder se sam prebaci)
"""
import hashlib
import json
import math
import re
import shutil
import warnings
import os
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import urllib.error
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import sys
import traceback


def _migrate_old_data():
    """Ako postoji stari LYNX / Nyxora / Zentor / BB Launcher folder, prebaci ga u FELYX (verzije, modovi, podešavanja ostaju)."""
    new = Path.home() / ".felyx"
    for name in (".lynx", ".nyxora", ".zentor", ".bblauncher"):
        old = Path.home() / name
        try:
            if old.exists() and not new.exists():
                old.rename(new)
                for ico in ("icon.ico", "zentor_v2.ico", "nyxora_v1.ico", "nyxora_v3.ico", "lynx_v2.ico", "lynx_v3.ico"):
                    if (new / ico).exists():
                        (new / ico).unlink()
        except Exception:
            pass


_migrate_old_data()


def _fatal(msg):
    try:
        import ctypes
        _h = ctypes.windll.kernel32.GetConsoleWindow()
        if _h:
            ctypes.windll.user32.ShowWindow(_h, 5)
    except Exception:
        pass
    print("\n" + "=" * 60)
    print(msg)
    print("=" * 60)
    try:
        log = Path.home() / ".felyx" / "crash.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(msg, encoding="utf-8")
        print(f"\nGreška je sačuvana u: {log}")
    except Exception:
        pass
    try:
        input("\nPritisni Enter da zatvoriš...")
    except EOFError:
        pass
    sys.exit(1)


try:
    import tkinter  # noqa: F401
except ImportError:
    _fatal("Tvoj Python nema tkinter.\nPonovo instaliraj Python sa python.org i ostavi čekirano 'tcl/tk and IDLE'.")

REQUIRED = ["customtkinter", "minecraft-launcher-lib", "pillow"]


def _auto_install():
    """Sam instalira biblioteke koje fale (samo prvi put)."""
    import subprocess as sp
    print("FELYX: prvi put pokrećeš, instaliram potrebne biblioteke...")
    print("Ovo traje minut, ne zatvaraj prozor.\n")
    try:
        sp.run([sys.executable, "-m", "pip", "--version"], check=True, capture_output=True)
    except Exception:
        print("Postavljam pip...")
        sp.run([sys.executable, "-m", "ensurepip", "--upgrade"], check=False)
    cmd = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", *REQUIRED]
    if sp.run(cmd).returncode != 0:
        # bez admin prava, probaj za trenutnog korisnika
        if sp.run(cmd + ["--user"]).returncode != 0:
            _fatal("Nisam uspeo da instaliram biblioteke.\nProveri internet konekciju i probaj ponovo.")
    import importlib
    import site
    importlib.invalidate_caches()
    try:
        user_site = site.getusersitepackages()
        if user_site not in sys.path:
            sys.path.append(user_site)
    except Exception:
        pass
    print("\nGotovo! Pokrećem launcher...\n")


try:
    import customtkinter as ctk
    import minecraft_launcher_lib as mll
    from PIL import Image, ImageOps, ImageEnhance, ImageFilter
except ImportError:
    _auto_install()
    try:
        import customtkinter as ctk
        import minecraft_launcher_lib as mll
        from PIL import Image, ImageOps, ImageEnhance, ImageFilter
    except ImportError as e:
        if e.name in ("tkinter", "_tkinter"):
            _fatal("Tvoj Python nema tkinter.\nPonovo instaliraj Python sa python.org i ostavi čekirano 'tcl/tk and IDLE'.")
        _fatal(f"Biblioteka {e.name} je instalirana ali ne može da se učita.\n"
               f"Zatvori i pokreni launcher ponovo.")

try:
    import minecraft_launcher_lib.mod_loader  # noqa: F401  (Fabric/Forge/Quilt/NeoForge)
except ImportError:
    import subprocess as _sp
    print("Ažuriram minecraft-launcher-lib (treba za Forge/NeoForge/Quilt)...")
    _sp.run([sys.executable, "-m", "pip", "install", "-U", "--disable-pip-version-check", "minecraft-launcher-lib"])
    _fatal("Biblioteka je ažurirana.\nZatvori i pokreni launcher ponovo.")

warnings.filterwarnings("ignore", category=DeprecationWarning)

APP_NAME = "FELYX"
APP_VERSION = "3.0"
DISCORD_APP_ID = "1578147763613601954"   # Felyx Discord app; Rich Presence slika: "felyx"
BASE = Path.home() / ".felyx"
MC_DIR = BASE / "minecraft"
INST_DIR = BASE / "instances"
CONFIG_FILE = BASE / "config.json"
CACHE = BASE / "cache"
CONTENT_URL = "https://launchercontent.mojang.com"
MANIFEST_URL = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
USER_AGENT = f"felyx-launcher/{APP_VERSION} (python)"
MS_PORT = 53682
MS_REDIRECT = f"http://localhost:{MS_PORT}/callback"

# ---------- Boje (crno-bijela, glass) ----------
BG = "#070708"          # skoro crna pozadina
PANEL = "#111113"       # "staklo" (paneli)
PANEL_2 = "#1a1a1d"     # svjetlije staklo (polja, dugmad)
SETTINGS_SHEET = "#0b0b0d"   # panel podešavanja iznad zamućene pozadine
BORDER = "#2a2a2f"      # tanke ivice panela
ACCENT = "#ededf0"      # bijela (FELYX crno-bijela tema)
ACCENT_HOVER = "#ffffff"
ACCENT_DARK = "#26262b"  # tamno siva za izabrane stvari
ACCENT_LIGHT = "#e4e4e7"
ON_ACCENT = "#0a0a0b"   # tekst na bijelim dugmadima
EMERALD = "#2ecc71"       # smaragdno zelena: Igraj, aktivni tab, RAM krug, današnji dan
EMERALD_HOVER = "#48dc88"
EMERALD_DIM = "#1f8f4f"   # tamnija zelena (pulsiranje dok se pokreće)
ON_EMERALD = "#ffffff"
NAV_SEL = "#15241b"       # pozadina aktivnog taba (blago zelena)
NAV_SEL_TEXT = "#ffffff"
SEG_SEL = "#3a3a41"     # izabrano dugme u segmentima
SEG_SEL_HOVER = "#4a4a52"
TEXT = "#f5f5f6"
MUTED = "#8b8b94"
RED = "#f0525a"
R = 14      # zaobljeni uglovi
PILL = 24   # okrugla dugmad (Igraj)


DEFAULT_CONFIG = {
    "username": "Steve_123",
    "ms_client_id": "",
    "account": None,  # {"name", "id", "refresh_token"} kad je Microsoft prijava aktivna
    "ram_gb": 4,
    "jvm_args": "",
    "java_opt": True,      # optimizovani G1GC flagovi
    "java_path": "",       # prazno = automatski (launcher skida pravu Javu)
    "fullscreen": False,
    "smooth_mode": False,  # Smooth mod: igra odmah dobije sav RAM + podešavanja za glađu igru
    "res_custom": False,
    "res_w": 1280,
    "res_h": 720,
    "close_on_launch": True,
    "discord_rpc": True,     # Discord status (Rich Presence)
    "fabric": False,     # staro (v2.0): samo za prebacivanje na "loaders"
    "loaders": {},       # loader po verziji, npr. {"1.20.1": "forge", "1.21.4": "fabric"}
    "show_console": False,
    "selected": "Survival",
    "instances": [
        {"name": "Survival", "version": "1.21.4", "loader": "fabric", "last_played": 0},
    ],
}

NEWS = [
    ("Modovi", "Instaliraj Fabric, Forge, Quilt i NeoForge modove direktno iz taba Modovi."),
    ("Loader po verziji", "U tabu Verzije izaberi Vanilla, Fabric, Forge, Quilt ili NeoForge za svaku verziju."),
]


# ---------- Pomocne funkcije ----------
def load_config():
    BASE.mkdir(parents=True, exist_ok=True)
    if CONFIG_FILE.exists():
        try:
            cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            for k, v in DEFAULT_CONFIG.items():
                cfg.setdefault(k, v)
            return cfg
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT_CONFIG))


def save_config(cfg):
    BASE.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")


class NetMeter:
    """Broji šta se stvarno skida sa interneta (bajtovi, vrijeme), da loading ekran pokaže
    pravo stanje: koliko MB, kojom brzinom, i da čeka koliko god treba dok se skida."""

    def __init__(self):
        self.lock = threading.Lock()
        self.reset()

    def reset(self):
        self.done = 0           # skinuto bajtova (ukupno)
        self.cur = 0            # trenutni fajl: skinuto
        self.cur_total = 0      # trenutni fajl: veličina (0 = ne zna se)
        self.files = 0          # koliko fajlova je skinuto
        self.seconds = 0.0      # koliko je ukupno trajalo skidanje
        self.active = False
        self.last = time.perf_counter()   # poslednji put kad je stigao neki bajt

    def speed(self):
        return self.done / self.seconds if self.seconds > 0.2 else 0.0


NET = NetMeter()


def _read_stream(r, out):
    """Čita odgovor u komadima i javlja NET-u napredak (za loading ekran)."""
    try:
        total = int(r.headers.get("Content-Length") or 0)
    except Exception:
        total = 0
    t = time.perf_counter()
    with NET.lock:
        NET.active, NET.cur, NET.cur_total = True, 0, total
    try:
        while True:
            chunk = r.read(64 * 1024)
            if not chunk:
                break
            out(chunk)
            now = time.perf_counter()
            with NET.lock:
                NET.cur += len(chunk)
                NET.done += len(chunk)
                NET.seconds += now - t
                NET.last = t = now
    finally:
        with NET.lock:
            NET.active = False
            NET.files += 1


def http_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    buf = bytearray()
    with urllib.request.urlopen(req, timeout=20) as r:
        _read_stream(r, buf.extend)
    return json.loads(bytes(buf).decode("utf-8"))


def download(url, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
        _read_stream(r, f.write)


def cache_fresh(name, max_age):
    f = CACHE / name
    try:
        return f.exists() and time.time() - f.stat().st_mtime < max_age
    except Exception:
        return False


def image_cache_path(url):
    full = url if url.startswith("http") else CONTENT_URL + url
    ext = os.path.splitext(urllib.parse.urlparse(full).path)[1] or ".jpg"
    return full, CACHE / "img" / (hashlib.sha1(full.encode()).hexdigest() + ext)


def cached_json(url, name, max_age=3600):
    """Skine JSON i sačuva ga; bez interneta vrati poslednju sačuvanu kopiju."""
    f = CACHE / name
    if f.exists() and time.time() - f.stat().st_mtime < max_age:
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            pass
    try:
        data = http_json(url)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(data), encoding="utf-8")
        return data
    except Exception:
        if f.exists():
            return json.loads(f.read_text(encoding="utf-8"))
        raise


def fetch_image(url):
    """Skine sliku jednom i čuva je u cache folderu."""
    full, f = image_cache_path(url)
    if not f.exists():
        tmp = f.with_suffix(".part")
        download(full, tmp)
        tmp.replace(f)
    return f


def is_installed(version_id):
    return (MC_DIR / "versions" / version_id / f"{version_id}.json").exists()


# Široke slike za svaki veliki update (Minecraft Wiki). Mojang za starije verzije nema slike,
# a za novije ima samo male kvadratne, pa se na velikoj pločici ne vidi skoro ništa.
WIKI_IMG = "https://minecraft.wiki/w/Special:FilePath/"
ERA_ART = {
    "1.21": "Tricky_Trials_Key_Art.png",
    "1.20": "Trails_%26_Tales_key_art.png",
    "1.19": "Wild_key_art.png",
    "1.18": "Caves_%26_Cliffs_(Part_II)_Artwork.jpg",
    "1.17": "Caves_%26_Cliffs_(Part_II)_Artwork.jpg",
    "1.16": "NetherUpdateArtwork.png",
    "1.15": "Buzzy_Bees.png",
    "1.14": "Village_%26_Pillage_art.jpg",
    "1.13": "Update_Aquatic.jpg",
    "1.12": "World_of_Color_Update.png",
    "1.11": "Exploration_Update_Artwork.jpg",
    "1.10": "Frostburn_Update.png",
    "1.9": "Combat_Update_nologo.png",
    "1.8": "The_Bountiful_Update.png",
    "1.7": "Horse_Update_Wallpaper.jpg",
    "1.6": "Horse_Update_Wallpaper.jpg",
    "1.5": "Redstone_Update_Pre-release_Banner2.png",
    "1.4": "Pretty_Scary_Update_announcement.png",
    "1.3": "Adventure_Update_Cover_dark.png",
    "1.2": "Adventure_Update_Cover_dark.png",
    "1.1": "Adventure_Update_Cover_dark.png",
    "1.0": "Adventure_Update_Cover_dark.png",
    "beta": "Beta1.8.1_house.jpg",
    "alpha": "Halloween_Update_Screenshot.png",
}


def era_art(version):
    """Slika update-a kojem verzija pripada (1.12.2 -> World of Color, b1.7.3 -> Beta…)."""
    v = (version or "").lower()
    if v.startswith("b1.8"):
        key = "1.0"
    elif v.startswith("b"):
        key = "beta"
    elif v[:1] in ("a", "c") or v.startswith(("inf", "rd-")):
        key = "alpha"
    else:
        parts = v.split("-")[0].split(".")
        key = ".".join(parts[:2])
        # 1.21.2+ su "drops" sa svojom slikom (Garden Awakens, Copper Age…) -> uzima se HD slika iz članka
        if key == "1.21" and len(parts) > 2 and parts[2].isdigit() and int(parts[2]) >= 2:
            return None
    f = ERA_ART.get(key)
    return WIKI_IMG + f if f else None


def article_hero(version):
    """HD široka slika za verzije bez wiki slike (26.x…): glavna slika iz Mojangovog članka
    na minecraft.net (npr. 1170x500) umjesto male kvadratne 540x540 iz patch notes-a."""
    v = (version or "").split("-")[0]
    if not re.fullmatch(r"\d+\.\d+(\.\d+)?", v):
        return None
    f = CACHE / "article_hero.json"
    try:
        db = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        db = {}
    rec = db.get(v)
    if rec and (rec.get("url") or time.time() - rec.get("t", 0) < 86400):
        return rec.get("url")
    url = None
    slugs = ["minecraft-java-edition-" + v.replace(".", "-")]
    parts = v.split(".")
    if len(parts) == 3:      # 26.1.2 nema svoj članak -> slika od 26.1
        slugs.append("minecraft-java-edition-" + "-".join(parts[:2]))
    for slug in slugs:
        try:
            req = urllib.request.Request("https://www.minecraft.net/en-us/article/" + slug,
                                         headers={"User-Agent": "Mozilla/5.0 " + USER_AGENT})
            with urllib.request.urlopen(req, timeout=15) as r:
                html = r.read().decode("utf-8", "ignore")
            m = re.search(r'property="og:image"\s+content="([^"]+)"', html) or \
                re.search(r'content="([^"]+)"\s+property="og:image"', html)
            if m:
                url = m.group(1)
                if url.startswith("/"):
                    url = "https://www.minecraft.net" + url
                break
        except Exception:
            continue
    db[v] = {"url": url, "t": time.time()}
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(db), encoding="utf-8")
    except Exception:
        pass
    return url


TYPE_LABEL = {"release": "Release", "snapshot": "Snapshot", "old_beta": "Beta", "old_alpha": "Alpha"}


class Media:
    """Slike i podaci sa Mojang servera: verzije, patch notes slike, vesti."""

    def __init__(self):
        self.versions = []      # [{id, type, releaseTime}]
        self.latest = {}
        self.patch_img = {}     # verzija -> url slike
        self.news = []          # Java Edition vesti
        self.ready = False

    def load(self, progress=lambda frac, text: None):
        net = lambda name, age, what: ("Čitam " if cache_fresh(name, age) else "Preuzimam ") + what
        progress(0.0, net("versions.json", 3600, "listu verzija…"))
        try:
            m = cached_json(MANIFEST_URL, "versions.json")
            self.versions = m.get("versions", [])
            self.latest = m.get("latest", {})
        except Exception:
            pass
        progress(0.34, net("patchnotes.json", 6 * 3600, "patch notes…"))
        try:
            pn = cached_json(CONTENT_URL + "/v2/javaPatchNotes.json", "patchnotes.json", 6 * 3600)
            for e in pn.get("entries", []):
                if e.get("image", {}).get("url"):
                    self.patch_img.setdefault(e["version"], e["image"]["url"])
        except Exception:
            pass
        progress(0.67, net("news.json", 3 * 3600, "novosti…"))
        try:
            nw = cached_json(CONTENT_URL + "/v2/news.json", "news.json", 3 * 3600)
            self.news = [n for n in nw.get("entries", []) if n.get("category") == "Minecraft: Java Edition"]
        except Exception:
            pass
        progress(1.0, "Novosti učitane")
        self.ready = True

    def version_image(self, version, wide=False):
        if wide:
            art = era_art(version)      # velika pločica: široka slika update-a ako postoji
            if art:
                return art
        if version in self.patch_img:
            return self.patch_img[version]
        base = version.split("-")[0]      # 1.21.5-pre1 -> 1.21.5
        if base in self.patch_img:
            return self.patch_img[base]
        if not wide:
            art = era_art(version)      # stare verzije: slika njihovog update-a
            if art:
                return art
        parts = base.split(".")
        while len(parts) > 2:  # 1.20.1 -> 1.20
            parts = parts[:-1]
            if ".".join(parts) in self.patch_img:
                return self.patch_img[".".join(parts)]
        rel = self.latest.get("release")
        if rel in self.patch_img:
            return self.patch_img[rel]
        return next(iter(self.patch_img.values()), None)

    def release_ids(self, snapshots=False, old=False):
        out = []
        for v in self.versions:
            t = v["type"]
            if t == "release" or (snapshots and t == "snapshot") or (old and t.startswith("old_")):
                out.append(v["id"])
        return out

    def info(self, version_id):
        return next((v for v in self.versions if v["id"] == version_id), None)


def offline_uuid(name):
    return uuid.uuid3(uuid.NAMESPACE_DNS, "OfflinePlayer:" + name).hex


# ---------- Microsoft prijava (device code -> Xbox Live -> XSTS -> Minecraft) ----------
MS_SCOPE = "XboxLive.signin offline_access"
MS_TENANT_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0"
# Bez Azure Client ID-a: prijava preko login.live.com sa ID-em zvaničnog Minecraft launchera
LIVE_CLIENT_ID = "00000000402b5328"
LIVE_URL = "https://login.live.com"
LIVE_SCOPE = "service::user.auth.xboxlive.com::MBI_SSL"


def ms_effective_client_id(cfg):
    """Ako igrač nije upisao svoj Azure ID, koristi se ugrađeni (bez podešavanja)."""
    return (cfg.get("ms_client_id") or "").strip() or LIVE_CLIENT_ID


def _is_live(client_id):
    return client_id == LIVE_CLIENT_ID


class MSAuthError(Exception):
    """Greška u prijavi sa porukom koju može da vidi igrač."""


class MSCancelled(Exception):
    pass


def _post(url, data=None, json_body=None, headers=None, timeout=20):
    """POST koji vrati (status, json) i ne puca na 4xx (treba nam telo greške)."""
    h = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if json_body is not None:
        body = json.dumps(json_body).encode()
        h["Content-Type"] = "application/json"
    else:
        body = urllib.parse.urlencode(data or {}).encode()
        h["Content-Type"] = "application/x-www-form-urlencoded"
    h.update(headers or {})
    req = urllib.request.Request(url, data=body, headers=h, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw) if raw else {}
        except Exception:
            return e.code, {"raw": raw.decode("utf-8", "ignore")}
    except urllib.error.URLError:
        raise MSAuthError("Nema interneta ili Microsoft server ne odgovara.")


def _get(url, headers=None, timeout=20):
    h = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, {}
    except urllib.error.URLError:
        raise MSAuthError("Nema interneta ili Minecraft server ne odgovara.")


def ms_device_code(client_id):
    """Korak 1: Microsoft da kod koji igrač unese na microsoft.com/link."""
    if _is_live(client_id):
        st, d = _post(f"{LIVE_URL}/oauth20_connect.srf", {
            "client_id": client_id, "scope": LIVE_SCOPE, "response_type": "device_code"})
    else:
        st, d = _post(f"{MS_TENANT_URL}/devicecode", {"client_id": client_id, "scope": MS_SCOPE})
    if st != 200:
        err = d.get("error", "")
        if err in ("invalid_client", "unauthorized_client") or "AADSTS700016" in d.get("error_description", ""):
            raise MSAuthError("Azure Client ID nije dobar. Proveri ga u Podešavanjima.")
        if "AADSTS7000218" in d.get("error_description", ""):
            raise MSAuthError("U Azure aplikaciji uključi 'Allow public client flows'.")
        raise MSAuthError(f"Microsoft je odbio zahtev ({err or st}).")
    return d  # user_code, device_code, verification_uri, expires_in, interval


def ms_poll_token(client_id, dc, cancel_event):
    """Korak 2: čeka dok igrač ne potvrdi prijavu u browseru."""
    interval = int(dc.get("interval", 5))
    end = time.time() + int(dc.get("expires_in", 900))
    while time.time() < end:
        for _ in range(interval * 10):
            if cancel_event.is_set():
                raise MSCancelled()
            time.sleep(0.1)
        token_url = f"{LIVE_URL}/oauth20_token.srf" if _is_live(client_id) else f"{MS_TENANT_URL}/token"
        st, d = _post(token_url, {
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            "client_id": client_id, "device_code": dc["device_code"]})
        if st == 200:
            return d
        err = d.get("error")
        if err == "authorization_pending":
            continue
        if err == "slow_down":
            interval += 5
            continue
        if err == "authorization_declined":
            raise MSAuthError("Prijava je odbijena u browseru.")
        if err in ("expired_token", "code_expired"):
            break
        raise MSAuthError(f"Microsoft prijava nije uspela ({err or st}).")
    raise MSAuthError("Kod je istekao. Pokušaj ponovo.")


def ms_refresh_token(client_id, refresh_token):
    live = _is_live(client_id)
    st, d = _post(f"{LIVE_URL}/oauth20_token.srf" if live else f"{MS_TENANT_URL}/token", {
        "grant_type": "refresh_token", "client_id": client_id,
        "refresh_token": refresh_token, "scope": LIVE_SCOPE if live else MS_SCOPE})
    if st != 200:
        raise MSAuthError("Microsoft sesija je istekla, prijavi se ponovo.")
    return d


XSTS_ERRORS = {
    2148916233: "Ovaj Microsoft nalog nema Xbox profil. Uloguj se jednom na minecraft.net pa probaj opet.",
    2148916235: "Xbox Live nije dostupan u tvojoj zemlji.",
    2148916236: "Nalog mora da prođe proveru godina na xbox.com.",
    2148916237: "Nalog mora da prođe proveru godina na xbox.com.",
    2148916238: "Ovo je dečiji nalog: roditelj mora da ga doda u Microsoft Family grupu.",
}


def minecraft_login(ms_access_token, status=lambda t: None, live=False):
    """Korak 3-5: Microsoft token -> Xbox Live -> XSTS -> Minecraft token + profil."""
    status("Povezujem Xbox Live…")
    st, xbl = _post("https://user.auth.xboxlive.com/user/authenticate", json_body={
        "Properties": {"AuthMethod": "RPS", "SiteName": "user.auth.xboxlive.com",
                       "RpsTicket": ("t=" if live else "d=") + ms_access_token},
        "RelyingParty": "http://auth.xboxlive.com", "TokenType": "JWT"})
    if st != 200:
        raise MSAuthError("Xbox Live prijava nije uspela.")
    uhs = xbl["DisplayClaims"]["xui"][0]["uhs"]

    status("Proveravam Xbox nalog…")
    st, xsts = _post("https://xsts.auth.xboxlive.com/xsts/authorize", json_body={
        "Properties": {"SandboxId": "RETAIL", "UserTokens": [xbl["Token"]]},
        "RelyingParty": "rp://api.minecraftservices.com/", "TokenType": "JWT"})
    if st != 200:
        raise MSAuthError(XSTS_ERRORS.get(xsts.get("XErr"), f"Xbox provera nije uspela ({xsts.get('XErr', st)})."))

    status("Prijavljujem se na Minecraft…")
    st, mc = _post("https://api.minecraftservices.com/authentication/login_with_xbox",
                   json_body={"identityToken": f"XBL3.0 x={uhs};{xsts['Token']}"})
    if st == 403:
        raise MSAuthError("Mojang još nije odobrio ovaj Azure Client ID za Minecraft. "
                          "Prijavi aplikaciju na aka.ms/mce-reviewappid i sačekaj odobrenje.")
    if st != 200:
        raise MSAuthError(f"Minecraft prijava nije uspela ({st}).")

    status("Učitavam profil…")
    st, prof = _get("https://api.minecraftservices.com/minecraft/profile",
                    {"Authorization": "Bearer " + mc["access_token"]})
    if st == 404:
        raise MSAuthError("Ovaj nalog nema kupljen Minecraft: Java Edition.")
    if st != 200:
        raise MSAuthError(f"Ne mogu da učitam Minecraft profil ({st}).")
    return {"name": prof["name"], "id": prof["id"], "access_token": mc["access_token"],
            "expires_at": time.time() + int(mc.get("expires_in", 86400)) - 300}


def head_url(uuid_hex, size=64):
    return f"https://mc-heads.net/avatar/{uuid_hex}/{size}"


GAME_DIR = BASE / "game"   # zajednički folder za obične (vanilla) verzije: svetovi, opcije, resource packovi


# ---------- RAM i Java ----------
def total_ram_gb():
    """Koliko RAM-a ima računar (GB). Vrati 0 ako ne može da se pročita."""
    try:
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return round(m.ullTotalPhys / 1024 ** 3)
        if sys.platform == "darwin":
            out = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout
            return round(int(out.strip()) / 1024 ** 3)
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemTotal"):
                    return round(int(line.split()[1]) / 1024 ** 2)
    except Exception:
        pass
    return 0


def max_ram_gb():
    """Najviše što smemo dati igri: ostavi 2 GB za Windows (min 2, max 32)."""
    t = total_ram_gb()
    return max(2, min(32, t - 2)) if t else 16


def recommended_ram_gb():
    t = total_ram_gb()
    if not t:
        return 4
    if t <= 4:
        return 2
    if t <= 8:
        return 4
    if t <= 16:
        return 6
    return 8


# Poznati flagovi za glatkiju igru (manje zastajkivanja od garbage collectora)
OPT_FLAGS = ["-XX:+UseG1GC", "-XX:+ParallelRefProcEnabled", "-XX:MaxGCPauseMillis=200",
             "-XX:+UnlockExperimentalVMOptions", "-XX:+DisableExplicitGC", "-XX:G1NewSizePercent=30",
             "-XX:G1MaxNewSizePercent=40", "-XX:G1HeapRegionSize=8M", "-XX:G1ReservePercent=20",
             "-XX:InitiatingHeapOccupancyPercent=15"]


def build_jvm_args(cfg):
    """Java argumenti koji stvarno idu u igru: RAM (-Xmx/-Xms) + flagovi + tvoji argumenti."""
    import shlex
    ram = max(1, min(int(cfg.get("ram_gb", 4)), max_ram_gb()))
    # Smooth mod: igra odmah dobija sav RAM (bez trzaja dok Java usput povećava memoriju)
    xms = ram if cfg.get("smooth_mode") else max(1, min(2, ram // 2))
    args = [f"-Xmx{ram}G", f"-Xms{xms}G"]
    if cfg.get("java_opt", True):
        args += OPT_FLAGS
    try:
        extra = shlex.split(cfg.get("jvm_args", ""), posix=os.name != "nt")
    except ValueError:
        extra = cfg.get("jvm_args", "").split()
    # RAM se podešava klizačem, pa izbaci duple -Xmx/-Xms i flagove koji se već nalaze gore
    args += [a for a in extra if not a.startswith(("-Xmx", "-Xms")) and a not in args]
    return args, ram


def apply_game_options(game_dir, cfg):
    """Fullscreen ide u options.txt igre (tako ga i Minecraft sam čuva)."""
    f = Path(game_dir) / "options.txt"
    want = f"fullscreen:{'true' if cfg.get('fullscreen') else 'false'}"
    try:
        lines = f.read_text(encoding="utf-8").splitlines() if f.exists() else []
        lines = [l for l in lines if not l.startswith("fullscreen:")] + [want]
        if cfg.get("smooth_mode"):
            lines = smooth_options(lines)
        if cfg.get("felyx_pack", True):
            # crna pozadina umesto crvene na Mojang ekranu učitavanja (1.16+, ostale verzije ignorišu)
            lines = [l for l in lines if not l.startswith("darkMojangStudiosBackground:")] + ["darkMojangStudiosBackground:true"]
        f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        pass


def smooth_options(lines):
    """Smooth mod: podešavanja igre koja daju glađi FPS a ne kvare mnogo izgled."""
    cur = {}
    for l in lines:
        if ":" in l:
            k, v = l.split(":", 1)
            cur[k] = v
    want = {
        "entityShadows": "false",
        "renderClouds": '"fast"',
        "particles": "1",                 # smanjene čestice
        "biomeBlendRadius": "1",
        "enableVsync": "false",
        "maxFps": "260",                  # bez limita
        "entityDistanceScaling": "0.75",
        "prioritizeChunkUpdates": "0",
    }
    # render/simulation distance samo smanji ako je preveliko, ne diraj ako si već stavio manje
    for key, cap in (("renderDistance", 10), ("simulationDistance", 8)):
        try:
            val = int(cur.get(key, cap + 1))
        except ValueError:
            val = cap + 1
        want[key] = str(min(val, cap))
    lines = [l for l in lines if l.split(":", 1)[0] not in want]
    return lines + [f"{k}:{v}" for k, v in want.items()]


# ---------- FELYX resource pack (logo na glavnom meniju, radi i na Vanilli) ----------
FELYX_PACK_NAME = "FELYX"
_FONT5x7 = {
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
}


def pack_format_for(mc):
    """Koji pack_format traži koja verzija Minecrafta (None = verzija bez resource packova)."""
    m = re.match(r"^(\d+)\.(\d+)(?:\.(\d+))?", str(mc))
    if not m:
        return 999
    a, b, c = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    if a != 1:
        return 999                       # nove verzije (26.x i dalje)
    if b < 6:
        return None
    table = [((6, 0), 1), ((9, 0), 2), ((11, 0), 3), ((13, 0), 4), ((15, 0), 5), ((16, 2), 6),
             ((17, 0), 7), ((18, 0), 8), ((19, 0), 9), ((19, 3), 12), ((19, 4), 13), ((20, 0), 15),
             ((20, 2), 18), ((20, 3), 22), ((20, 5), 32), ((21, 0), 34), ((21, 2), 42), ((21, 4), 46),
             ((21, 5), 55), ((21, 6), 63), ((21, 7), 64), ((21, 9), 69), ((21, 11), 75)]
    fmt = 1
    for (mb, mcv), f in table:
        if (b, c) >= (mb, mcv):
            fmt = f
    if b > 21:
        fmt = 999
    return fmt


def _felyx_wordmark(scale=4):
    """FELYX natpis u Minecraft stilu (blokovi sa 3D senkom) + mačka, visina 44 'piksela' * scale."""
    from PIL import ImageDraw
    cell = 5 * scale                     # jedan blok slova
    depth = 3 * scale                    # 3D dubina
    text = "FELYX"
    tw = len(text) * 5 * cell + (len(text) - 1) * cell
    th = 7 * cell
    cat_h = 44 * scale
    gap = 6 * scale
    W = cat_h + gap + tw + depth + 2 * scale
    H = 44 * scale
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    try:
        cat = logo_image().resize((cat_h, cat_h), Image.LANCZOS)
        img.alpha_composite(cat, (0, 0))
    except Exception:
        pass
    d = ImageDraw.Draw(img)
    x0 = cat_h + gap
    y0 = (H - th - depth) // 2
    blocks = []
    for i, ch in enumerate(text):
        lx = x0 + i * 6 * cell
        for r, row in enumerate(_FONT5x7[ch]):
            for k, v in enumerate(row):
                if v == "1":
                    blocks.append((lx + k * cell, y0 + r * cell))
    o = scale                            # crni obrub
    for bx, by in blocks:                # obrub + dubina
        d.rectangle([bx - o, by - o, bx + cell + depth + o - 1, by + cell + depth + o - 1], fill=(0, 0, 0, 255))
    for bx, by in blocks:                # strana bloka (tamno siva)
        for t in range(1, depth + 1):
            d.rectangle([bx + t, by + t, bx + cell + t - 1, by + cell + t - 1], fill=(70, 70, 76, 255))
    for bx, by in blocks:                # lice bloka (belo -> svetlo sivo)
        for yy in range(cell):
            g = int(255 - 45 * ((by - y0 + yy) / th))
            d.line([bx, by + yy, bx + cell - 1, by + yy], fill=(g, g, min(255, g + 6), 255))
        d.line([bx, by, bx + cell - 1, by], fill=(255, 255, 255, 255), width=max(1, scale // 2))
    return img


def _felyx_panorama(size=1024):
    """6 strana kocke za pozadinu glavnog menija: tamni gradijent, zvezdice i mačka spreda."""
    import random
    from PIL import ImageDraw, ImageFilter
    top_c, bot_c = (6, 6, 9), (34, 34, 42)
    rnd = random.Random(1337)

    def side(i):
        im = Image.new("RGBA", (size, size))
        d = ImageDraw.Draw(im)
        for y in range(size):
            t = y / (size - 1)
            c = tuple(int(top_c[k] + (bot_c[k] - top_c[k]) * t) for k in range(3))
            d.line([0, y, size, y], fill=c + (255,))
        for _ in range(140):                       # zvezdice
            x, y = rnd.randrange(8, size - 8), rnd.randrange(8, int(size * 0.75))
            r = rnd.choice((1, 1, 1, 2, 2, 3))
            a = rnd.randrange(90, 230)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a))
        glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))   # svetlo pri dnu (horizont)
        gd = ImageDraw.Draw(glow)
        gd.ellipse([-size // 2, int(size * 0.72), size + size // 2, int(size * 1.5)], fill=(120, 120, 140, 60))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(size // 12)))
        if i == 0:
            try:
                cat = logo_image().resize((int(size * 0.55),) * 2, Image.LANCZOS)
                a = cat.getchannel("A").point(lambda v: int(v * 0.35))
                cat.putalpha(a)
                im.alpha_composite(cat, ((size - cat.width) // 2, int(size * 0.18)))
            except Exception:
                pass
        return im

    faces = [side(i) for i in range(4)]
    faces.append(Image.new("RGBA", (size, size), top_c + (255,)))   # gore
    faces.append(Image.new("RGBA", (size, size), bot_c + (255,)))   # dole
    return faces


def build_felyx_pack(game_dir, mc):
    """Napravi FELYX resource pack za ovu verziju i uključi ga u options.txt."""
    fmt = pack_format_for(mc)
    if fmt is None:
        return False
    s = 4
    rp = Path(game_dir) / "resourcepacks" / FELYX_PACK_NAME
    tex = rp / "assets" / "minecraft" / "textures" / "gui" / "title"
    tex.mkdir(parents=True, exist_ok=True)
    mark = _felyx_wordmark(s)
    if fmt >= 15:
        # 1.20+: ceo logo je jedna slika 256x64, crta se 256x44
        logo = Image.new("RGBA", (256 * s, 64 * s), (0, 0, 0, 0))
        m = mark.copy()
        if m.width > 256 * s:
            m = m.resize((256 * s, int(m.height * 256 * s / m.width)), Image.LANCZOS)
        logo.alpha_composite(m, ((256 * s - m.width) // 2, (44 * s - m.height) // 2))
    else:
        # starije: logo 310x44 isečen na dve polovine 155x44 u slici 256x256
        full = Image.new("RGBA", (310 * s, 44 * s), (0, 0, 0, 0))
        full.alpha_composite(mark, ((310 * s - mark.width) // 2, 0))
        logo = Image.new("RGBA", (256 * s, 256 * s), (0, 0, 0, 0))
        logo.alpha_composite(full.crop((0, 0, 155 * s, 44 * s)), (0, 0))
        logo.alpha_composite(full.crop((155 * s, 0, 310 * s, 44 * s)), (0, 45 * s))
    logo.save(tex / "minecraft.png")
    try:
        (tex / "minceraft.png").write_bytes((tex / "minecraft.png").read_bytes())
    except Exception:
        pass
    Image.new("RGBA", (128 * s, 16 * s), (0, 0, 0, 0)).save(tex / "edition.png")   # skloni "Java Edition"
    bg = tex / "background"
    if not (bg / "felyx_v1").exists():                    # pozadina se pravi samo jednom
        bg.mkdir(parents=True, exist_ok=True)
        for i, face in enumerate(_felyx_panorama()):
            face.convert("RGB").save(bg / f"panorama_{i}.png")
        (bg / "felyx_v1").write_text("ok", encoding="utf-8")
    try:
        logo_image().resize((128, 128), Image.LANCZOS).save(rp / "pack.png")
    except Exception:
        pass
    if fmt >= 4:
        try:
            _felyx_menu_titles(rp, game_dir)
        except Exception:
            pass
    if fmt >= 65:
        # 1.21.9+ i 26.x: samo min_format/max_format (pack_format i supported_formats ne smeju da postoje)
        pack = {"description": "§fFELYX §7launcher", "min_format": 65, "max_format": 9999}
    else:
        pack = {"pack_format": fmt, "description": "§fFELYX §7launcher"}
        if fmt >= 18:
            pack["supported_formats"] = [fmt, fmt]
    (rp / "pack.mcmeta").write_text(json.dumps({"pack": pack}, ensure_ascii=False, indent=2), encoding="utf-8")

    # uključi pack u options.txt (zadrži packove koje je igrač već upalio)
    f = Path(game_dir) / "options.txt"
    entry = f"file/{FELYX_PACK_NAME}" if fmt >= 4 else FELYX_PACK_NAME
    lines = f.read_text(encoding="utf-8", errors="ignore").splitlines() if f.exists() else []
    packs = None
    for l in lines:
        if l.startswith("resourcePacks:"):
            try:
                packs = json.loads(l.split(":", 1)[1])
            except Exception:
                packs = None
    if not isinstance(packs, list):
        packs = ["vanilla"] if fmt >= 4 else []
    packs = [p for p in packs if p not in (FELYX_PACK_NAME, f"file/{FELYX_PACK_NAME}")] + [entry]
    out = []
    for l in lines:
        if l.startswith("resourcePacks:"):
            continue
        if l.startswith("incompatibleResourcePacks:"):
            try:
                inc = [p for p in json.loads(l.split(":", 1)[1]) if p != entry]
                l = "incompatibleResourcePacks:" + json.dumps(inc)
            except Exception:
                pass
        out.append(l)
    out.append("resourcePacks:" + json.dumps(packs))
    f.write_text("\n".join(out) + "\n", encoding="utf-8")
    return True


FELYX_GLYPH = "\ue9f0"


def _felyx_menu_titles(rp, game_dir):
    """1.13+: FELYX logo kao 'slovo' u fontu, pa ga stavi umesto naslova Options i Game Menu (ESC)."""
    mark = _felyx_wordmark(2)
    w = min(256, mark.width)
    h = max(1, int(mark.height * w / mark.width))
    glyph = Image.new("RGBA", (256, h), (0, 0, 0, 0))
    glyph.alpha_composite(mark.resize((w, h), Image.LANCZOS), (0, 0))
    ftex = rp / "assets" / "minecraft" / "textures" / "font"
    ftex.mkdir(parents=True, exist_ok=True)
    glyph.save(ftex / "felyx_logo.png")
    fdir = rp / "assets" / "minecraft" / "font"
    fdir.mkdir(parents=True, exist_ok=True)
    font_def = {"providers": [{"type": "bitmap", "file": "minecraft:font/felyx_logo.png",
                               "ascent": 20, "height": 22, "chars": [FELYX_GLYPH]}]}
    (fdir / "default.json").write_text(json.dumps(font_def), encoding="utf-8")
    # naslovi koje menjamo: Options ekran i ESC meni
    titles = {"options.title": FELYX_GLYPH, "menu.game": FELYX_GLYPH}
    langs = {"en_us"}
    try:
        for l in (Path(game_dir) / "options.txt").read_text(encoding="utf-8", errors="ignore").splitlines():
            if l.startswith("lang:"):
                langs.add(l.split(":", 1)[1].strip().lower() or "en_us")
    except Exception:
        pass
    ldir = rp / "assets" / "minecraft" / "lang"
    ldir.mkdir(parents=True, exist_ok=True)
    for lg in langs:
        (ldir / f"{lg}.json").write_text(json.dumps(titles), encoding="utf-8")


def instance_dir(inst):
    if inst.get("dir"):
        return Path(inst["dir"])
    return INST_DIR / inst["name"]


def version_instance(vid):
    """Obična verzija sa početne: pokreće se bez pravljenja instance."""
    return {"name": f"Minecraft {vid}", "version": vid, "loader": "vanilla",
            "dir": str(GAME_DIR), "is_version": True}


# ---------- Loaderi (Vanilla / Fabric / Forge / Quilt / NeoForge) ----------
LOADERS = [("vanilla", "Vanilla"), ("fabric", "Fabric"), ("forge", "Forge"),
           ("quilt", "Quilt"), ("neoforge", "NeoForge"), ("optifine", "OptiFine")]
LOADER_NAME = dict(LOADERS)
LOADER_ID = {name: lid for lid, name in LOADERS}
NO_MODS = ("vanilla", "optifine")       # OptiFine radi sam, bez Modrinth modova
MOD_LOADERS = [lid for lid, _ in LOADERS if lid not in NO_MODS]
_LOADER_SUPPORT = {}   # loader -> skup MC verzija koje podržava (puni se u pozadini)


LOADER_CACHE = "loader_support.json"
LOADER_CACHE_AGE = 6 * 3600


def load_loader_support(progress=lambda frac, text: None):
    """Lista verzija za svaki loader (da u meniju budu samo loaderi koji postoje za tu verziju).
    Čuva se na disku 6 h: obično se samo pročita, a skida se samo kad je stara ili je nema."""
    f = CACHE / LOADER_CACHE
    if cache_fresh(LOADER_CACHE, LOADER_CACHE_AGE):
        try:
            for lid, vers in json.loads(f.read_text(encoding="utf-8")).items():
                _LOADER_SUPPORT[lid] = set(vers)
            progress(1.0, "Loaderi spremni")
            return
        except Exception:
            pass
    ids = list(MOD_LOADERS) + ["optifine"]
    for i, lid in enumerate(ids):
        progress(i / len(ids), f"Preuzimam listu za {LOADER_NAME.get(lid, lid)}…")
        try:
            if lid == "optifine":
                _LOADER_SUPPORT["optifine"] = {_of_mc(b.get("mcversion", "")) for b in optifine_list()}
            else:
                vers = mll.mod_loader.get_mod_loader(lid).get_minecraft_versions(False)
                _LOADER_SUPPORT[lid] = set(vers)
        except Exception:
            pass
    got = {k: sorted(v) for k, v in _LOADER_SUPPORT.items() if v}
    if len(got) == len(ids):
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(got), encoding="utf-8")
        except Exception:
            pass
    elif f.exists():          # bez interneta: poslednja sačuvana lista
        try:
            for lid, vers in json.loads(f.read_text(encoding="utf-8")).items():
                _LOADER_SUPPORT.setdefault(lid, set(vers))
        except Exception:
            pass
    progress(1.0, "Loaderi spremni")


def loader_supported(lid, vid):
    if lid == "vanilla":
        return True
    known = _LOADER_SUPPORT.get(lid)
    return True if known is None else vid in known


def loaders_for(vid):
    return [lid for lid, _ in LOADERS if loader_supported(lid, vid)]


def get_loader(cfg, vid):
    """Loader izabran za tu verziju (Vanilla ako nije ništa izabrano)."""
    lid = (cfg.get("loaders") or {}).get(vid)
    if lid is None:
        lid = "fabric" if cfg.get("fabric") else "vanilla"
    return lid if lid in LOADER_NAME else "vanilla"


def set_loader(cfg, vid, lid):
    cfg.setdefault("loaders", {})[vid] = lid


def mods_loader(cfg, vid):
    """Za koji loader tražimo modove (Vanilla nema modove, pa onda Fabric)."""
    lid = get_loader(cfg, vid)
    return "fabric" if lid in NO_MODS else lid


def loader_instance(vid, lid):
    """Verzija + loader: svaki modovani loader ima svoj folder sa modovima, bez ručnog pravljenja instanci."""
    if lid == "vanilla":
        return version_instance(vid)
    return {"name": f"{LOADER_NAME[lid]} {vid}", "version": vid, "loader": lid,
            "dir": str(INST_DIR / f"{lid}-{vid}"), "is_version": True}


def fabric_instance(vid):
    return loader_instance(vid, "fabric")


def install_loader(mc, lid, callback=None, loader_ver=None):
    """Instalira loader preko vanilla verzije (koja mora biti skinuta) i vrati ID verzije za pokretanje."""
    if lid == "vanilla":
        return mc
    if lid == "optifine":
        return install_optifine(mc, callback)
    ml = mll.mod_loader.get_mod_loader(lid)
    name = LOADER_NAME[lid]
    if not ml.is_minecraft_version_supported(mc):
        raise RuntimeError(f"{name} ne postoji za Minecraft {mc}")
    loader_ver = loader_ver or ml.get_latest_loader_version(mc)
    version_id = ml.get_installed_version(mc, loader_ver)
    if is_installed(version_id):
        return version_id
    java = None
    info = mll.runtime.get_version_runtime_information(mc, str(MC_DIR))
    if info:
        java = mll.runtime.get_executable_path(info["name"], str(MC_DIR))
    return ml.install(mc, str(MC_DIR), loader_version=loader_ver, callback=callback, java=java) or version_id


# ===================== OPTIFINE =====================
# OptiFine nema javni API: listu i fajlove uzimamo s BMCLAPI mirrora, a ako on ne radi, direktno s optifine.net.
# Instalacija radi isto što i zvanični OptiFine installer: zakrpi vanilla jar (optifine.Patcher) i napravi verziju
# "<mc>-OptiFine_<izdanje>" koja se pokreće preko launchwrapper-a.
OPTIFINE_LIST_URL = "https://bmclapi2.bangbang93.com/optifine/versionList"


def _of_mc(v):
    """BMCLAPI piše 1.8.0 / 1.9.0, Minecraft 1.8 / 1.9."""
    return v[:-2] if v.count(".") == 2 and v.endswith(".0") and v.startswith("1.") else v


def optifine_list():
    return cached_json(OPTIFINE_LIST_URL, "optifine_versions.json", max_age=6 * 3600) or []


def optifine_latest(mc):
    """Najnovije OptiFine izdanje za verziju: stabilno ako postoji, inače najnoviji preview."""
    builds = [b for b in optifine_list() if _of_mc(b.get("mcversion", "")) == mc]
    if not builds:
        return None
    stable = [b for b in builds if not str(b.get("patch", "")).startswith("pre")]

    def key(b):
        m = re.match(r"([A-Z])(\d+)", str(b.get("patch", "")))
        return (m.group(1), int(m.group(2))) if m else ("", 0)

    if stable:
        return max(stable, key=key)

    def pkey(b):
        m = re.search(r"([A-Z])(\d+)$", b.get("type", ""))
        n = re.search(r"(\d+)", str(b.get("patch", "")))
        return ((m.group(1), int(m.group(2))) if m else ("", 0), int(n.group(1)) if n else 0)

    return max(builds, key=pkey)


def optifine_edition(b):
    """HD_U_I6 za stabilno, HD_U_K3_pre2 za preview."""
    patch = str(b["patch"])
    return f"{b['type']}_{patch}"


def _optifine_download(b, dest: Path):
    errors = []
    urls = [f"https://bmclapi2.bangbang93.com/optifine/{b['mcversion']}/{b['type']}/{b['patch']}"]
    for url in urls:
        try:
            download(url, dest)
            if dest.exists() and dest.stat().st_size > 100_000:
                return
        except Exception as e:
            errors.append(str(e))
    try:   # rezerva: optifine.net (stranica s reklamom ima pravi link)
        req = urllib.request.Request(f"https://optifine.net/adloadx?f={b['filename']}", headers={"User-Agent": USER_AGENT})
        page = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
        m = re.search(r"downloadx\?f=[^'\"]+", page)
        if not m:
            raise RuntimeError("nema linka na optifine.net")
        download("https://optifine.net/" + m.group(0).replace("&amp;", "&"), dest)
        if dest.exists() and dest.stat().st_size > 100_000:
            return
    except Exception as e:
        errors.append(str(e))
    raise RuntimeError("ne mogu skinuti OptiFine (" + "; ".join(errors[-2:]) + ")")


def install_optifine(mc, callback=None):
    """Instalira OptiFine za mc (vanilla mora biti skinuta) i vrati ID verzije za pokretanje."""
    import zipfile
    cb = callback or {}
    status = cb.get("setStatus", lambda t: None)
    b = optifine_latest(mc)
    if not b:
        raise RuntimeError(f"OptiFine ne postoji za Minecraft {mc}")
    ed = optifine_edition(b)
    version_id = f"{mc}-OptiFine_{ed}"
    lib_ver = f"{mc}_{ed}"
    lib = MC_DIR / "libraries" / "optifine" / "OptiFine" / lib_ver / f"OptiFine-{lib_ver}.jar"
    if is_installed(version_id) and lib.exists():
        return version_id
    base_json = MC_DIR / "versions" / mc / f"{mc}.json"
    base_jar = MC_DIR / "versions" / mc / f"{mc}.jar"
    if not base_jar.exists() or not base_json.exists():
        raise RuntimeError(f"prvo skini Minecraft {mc}")

    tmp_dir = BASE / "cache"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    installer = tmp_dir / b["filename"].replace("preview_", "")
    if not installer.exists() or installer.stat().st_size < 100_000:
        status(f"Skidam OptiFine {ed.replace('_', ' ')}…")
        _optifine_download(b, installer)

    status("Instaliram OptiFine…")
    lib.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(installer) as z:
        names = set(z.namelist())
        if "launchwrapper-of.txt" in names:
            lw_ver = z.read("launchwrapper-of.txt").decode().strip()
            lw_name = f"optifine:launchwrapper-of:{lw_ver}"
            lw_path = MC_DIR / "libraries" / "optifine" / "launchwrapper-of" / lw_ver / f"launchwrapper-of-{lw_ver}.jar"
            lw_path.parent.mkdir(parents=True, exist_ok=True)
            lw_path.write_bytes(z.read(f"launchwrapper-of-{lw_ver}.jar"))
            lw_lib = {"name": lw_name}
        elif "launchwrapper-2.0.jar" in names:
            lw_path = MC_DIR / "libraries" / "optifine" / "launchwrapper" / "2.0" / "launchwrapper-2.0.jar"
            lw_path.parent.mkdir(parents=True, exist_ok=True)
            lw_path.write_bytes(z.read("launchwrapper-2.0.jar"))
            lw_lib = {"name": "optifine:launchwrapper:2.0"}
        else:
            lw_lib = {"name": "net.minecraft:launchwrapper:1.12", "url": "https://libraries.minecraft.net/"}
        has_patcher = "optifine/Patcher.class" in names

    if has_patcher:
        java = None
        try:
            info = mll.runtime.get_version_runtime_information(mc, str(MC_DIR))
            if info:
                java = mll.runtime.get_executable_path(info["name"], str(MC_DIR))
        except Exception:
            java = None
        java = java or shutil.which("java")
        if not java:
            raise RuntimeError("nema Jave za instalaciju OptiFine-a")
        if os.name == "nt" and java.lower().endswith("javaw.exe"):
            alt = java[:-9] + "java.exe"
            java = alt if Path(alt).exists() else java
        out = lib.with_suffix(".tmp")
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        r = subprocess.run([java, "-cp", str(installer), "optifine.Patcher", str(base_jar), str(installer), str(out)],
                           capture_output=True, text=True, creationflags=flags, timeout=600)
        if r.returncode != 0 or not out.exists():
            raise RuntimeError("OptiFine patcher nije uspio: " + (r.stderr or r.stdout or "").strip()[-300:])
        out.replace(lib)
    else:
        shutil.copyfile(installer, lib)

    parent = json.loads(base_json.read_text(encoding="utf-8"))
    vj = {"id": version_id, "inheritsFrom": mc, "type": "release", "jar": mc,
          "time": parent.get("time", ""), "releaseTime": parent.get("releaseTime", ""),
          "mainClass": "net.minecraft.launchwrapper.Launch",
          "libraries": [{"name": f"optifine:OptiFine:{lib_ver}"}, lw_lib]}
    if "arguments" in parent:
        vj["arguments"] = {"game": ["--tweakClass", "optifine.OptiFineTweaker"]}
    else:
        vj["minecraftArguments"] = (parent.get("minecraftArguments", "") + " --tweakClass optifine.OptiFineTweaker").strip()
    vdir = MC_DIR / "versions" / version_id
    vdir.mkdir(parents=True, exist_ok=True)
    (vdir / f"{version_id}.json").write_text(json.dumps(vj, indent=2), encoding="utf-8")
    return version_id


MOD_CATS = {"optimization": "Optimizacija", "decoration": "Dekoracija", "utility": "Alati",
            "adventure": "Avantura", "library": "Biblioteka", "technology": "Tehnologija",
            "storage": "Skladište", "magic": "Magija", "worldgen": "Svijet", "food": "Hrana",
            "equipment": "Oprema", "social": "Društveno", "mobs": "Mobovi", "transportation": "Prevoz",
            "management": "Upravljanje", "game-mechanics": "Mehanike", "economy": "Ekonomija",
            "minigame": "Minigame", "cursed": "Cursed"}


def mod_category(hit):
    for c in hit.get("categories", []):
        if c in MOD_CATS:
            return MOD_CATS[c]
    return "Mod"


def _mod_loader_tags(loader):
    # Quilt pokreće i Fabric modove
    return ["quilt", "fabric"] if loader == "quilt" else [loader]


def search_mods(version, query="", category=None, limit=25, loader="fabric"):
    facets = [["project_type:mod"], [f"categories:{t}" for t in _mod_loader_tags(loader)],
              [f"versions:{version}"]]
    if category:
        facets.append([f"categories:{category}"])
    params = {"query": query, "facets": json.dumps(facets), "limit": limit,
              "index": "relevance" if query else "downloads"}
    return http_json("https://api.modrinth.com/v2/search?" + urllib.parse.urlencode(params))["hits"]


def installed_mod_ids(inst):
    f = instance_dir(inst) / "mods" / ".bb_mods.json"
    try:
        return set(json.loads(f.read_text()))
    except Exception:
        return set()


def mark_mod_installed(inst, pid):
    f = instance_dir(inst) / "mods" / ".bb_mods.json"
    ids = installed_mod_ids(inst)
    ids.add(pid)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(sorted(ids)))


def install_mod(pid, inst, seen=None):
    """Skine mod sa Modrinta u folder te verzije/loadera, zajedno sa obaveznim zavisnostima (npr. Fabric API)."""
    seen = set() if seen is None else seen
    if pid in seen or pid in installed_mod_ids(inst):
        return
    seen.add(pid)
    loader = inst.get("loader") if inst.get("loader") in MOD_LOADERS else "fabric"
    params = urllib.parse.urlencode({"loaders": json.dumps(_mod_loader_tags(loader)),
                                     "game_versions": json.dumps([inst["version"]])})
    versions = http_json(f"https://api.modrinth.com/v2/project/{pid}/version?{params}")
    if not versions:
        raise RuntimeError(f"nema verzije moda za {LOADER_NAME[loader]} {inst['version']}")
    v = versions[0]
    f = next((x for x in v["files"] if x.get("primary")), v["files"][0])
    download(f["url"], instance_dir(inst) / "mods" / f["filename"])
    mark_mod_installed(inst, pid)
    for dep in v.get("dependencies", []):
        if dep.get("dependency_type") == "required" and dep.get("project_id"):
            install_mod(dep["project_id"], inst, seen)


def unmark_mod(inst, pid):
    f = instance_dir(inst) / "mods" / ".bb_mods.json"
    ids = installed_mod_ids(inst)
    if pid in ids:
        ids.discard(pid)
        f.write_text(json.dumps(sorted(ids)))


def mod_files(inst):
    """Svi modovi u folderu (.jar uključeni, .jar.disabled ugašeni)."""
    d = instance_dir(inst) / "mods"
    if not d.exists():
        return []
    return sorted([f for f in d.iterdir() if f.is_file() and (f.name.endswith(".jar") or f.name.endswith(".jar.disabled"))],
                  key=lambda p: p.name.lower())


def mod_enabled(f):
    return Path(f).name.endswith(".jar")


def toggle_mod(f):
    f = Path(f)
    new = f.with_name(f.name[:-len(".disabled")]) if f.name.endswith(".disabled") else f.with_name(f.name + ".disabled")
    f.rename(new)
    return new


def _mr_post(path, body):
    req = urllib.request.Request("https://api.modrinth.com/v2" + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read() or b"{}")


def identify_mods(inst, files):
    """Prepozna modove na Modrinthu po sha1. Vrati {ime_fajla: {...}} sa imenom, ikonom, verzijom i update-om."""
    by_hash = {}
    for f in files:
        try:
            by_hash[_sha1(f)] = f
        except Exception:
            pass
    if not by_hash:
        return {}
    hashes = list(by_hash)
    found = _mr_post("/version_files", {"hashes": hashes, "algorithm": "sha1"}) or {}
    loader = inst.get("loader") if inst.get("loader") in MOD_LOADERS else "fabric"
    try:
        upd = _mr_post("/version_files/update", {"hashes": list(found), "algorithm": "sha1",
                                                 "loaders": _mod_loader_tags(loader),
                                                 "game_versions": [inst["version"]]}) if found else {}
    except Exception:
        upd = {}
    pids = sorted({v["project_id"] for v in found.values() if v.get("project_id")})
    projects = {}
    if pids:
        try:
            for pr in http_json("https://api.modrinth.com/v2/projects?" + urllib.parse.urlencode({"ids": json.dumps(pids)})):
                projects[pr["id"]] = pr
        except Exception:
            pass
    out = {}
    for h, v in found.items():
        f = by_hash.get(h)
        if not f:
            continue
        pr = projects.get(v.get("project_id"), {})
        new = upd.get(h)
        nf = None
        if new and new.get("id") != v.get("id") and new.get("files"):
            nf = next((x for x in new["files"] if x.get("primary")), new["files"][0])
        out[f.name] = {"pid": v.get("project_id"), "title": pr.get("title") or v.get("name") or f.name,
                       "icon": pr.get("icon_url"), "version": v.get("version_number", ""),
                       "update": ({"url": nf["url"], "filename": nf["filename"],
                                   "version": new.get("version_number", "")} if nf else None)}
    return out


def update_mod_file(inst, f, upd):
    """Zamijeni mod novom verzijom (ugašen mod ostaje ugašen)."""
    f = Path(f)
    was_on = mod_enabled(f)
    name = upd["filename"] + ("" if was_on else ".disabled")
    dest = f.with_name(name)
    tmp = f.with_name(upd["filename"] + ".part")
    download(upd["url"], tmp)
    if f.exists() and f != dest:
        f.unlink()
    os.replace(tmp, dest)
    return dest


def mod_count(inst):
    mods = instance_dir(inst) / "mods"
    return len(list(mods.glob("*.jar"))) if mods.exists() else 0


# ---------- Modpackovi (Modrinth .mrpack) ----------
MODPACK_DIR = BASE / "modpacks"
MRPACK_LOADERS = {"fabric-loader": "fabric", "quilt-loader": "quilt", "forge": "forge", "neoforge": "neoforge"}
PACK_CATS = {"adventure": "Avantura", "optimization": "Optimizacija", "technology": "Tehnologija",
             "magic": "Magija", "multiplayer": "Multiplayer", "quests": "Questovi", "kitchen-sink": "Sve i svašta",
             "lightweight": "Lagan", "challenging": "Izazovno", "combat": "Borba", "exploration": "Istraživanje"}


def pack_category(hit):
    cats = hit.get("categories", [])
    for c, name in PACK_CATS.items():
        if c in cats:
            return name
    return "Modpack"


def pack_loaders(hit):
    return [LOADER_NAME[c] for c in hit.get("categories", []) if c in LOADER_NAME and c != "vanilla"]


def search_modpacks(query="", version=None, category=None, limit=30):
    facets = [["project_type:modpack"]]
    if version:
        facets.append([f"versions:{version}"])
    if category:
        facets.append([f"categories:{category}"])
    params = {"query": query, "facets": json.dumps(facets), "limit": limit,
              "index": "relevance" if query else "downloads"}
    return http_json("https://api.modrinth.com/v2/search?" + urllib.parse.urlencode(params))["hits"]


def _safe_join(root: Path, rel: str):
    """Ne dozvoli da fajl iz modpacka ode van svog foldera."""
    rel = rel.replace("\\", "/").lstrip("/")
    target = (root / rel).resolve()
    if root.resolve() not in target.parents and target != root.resolve():
        raise RuntimeError(f"Nedozvoljena putanja u modpacku: {rel}")
    return target


def _sha1(path: Path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def modpack_versions(pid):
    """Sve verzije modpacka sa Modrinta (najnovije prvo), samo one koje imaju .mrpack."""
    out = []
    for v in http_json(f"https://api.modrinth.com/v2/project/{pid}/version"):
        if any(x["filename"].endswith(".mrpack") for x in v.get("files", [])):
            out.append(v)
    return out


def _retry(fn, tries=4, wait=0.6):
    """Windows/antivirus zna na tren zaključati fajl ili prekinuti vezu; probaj ponovo."""
    last = None
    for i in range(tries):
        try:
            return fn()
        except Exception as e:
            last = e
            time.sleep(wait * (i + 1))
    raise last


def _download_ok(url, dest: Path):
    tmp = dest.with_name(dest.name + ".part")
    _retry(lambda: download(url, tmp))
    _retry(lambda: os.replace(tmp, dest))


def install_modpack(hit, version=None, progress=None, chosen=None):
    """Skine .mrpack sa Modrinta, sve modove iz njega i overrides (configi itd.). Vrati zapis za config.
    chosen = tačno ta verzija modpacka (iz modpack_versions); inače najnovija stabilna za 'version'."""
    import zipfile
    from concurrent.futures import ThreadPoolExecutor
    pid = hit["project_id"]
    if chosen:
        versions = [chosen]
    else:
        versions = modpack_versions(pid)
        if version:
            versions = [v for v in versions if version in v.get("game_versions", [])]
        versions = sorted(versions, key=lambda v: v.get("version_type") != "release")   # stabilne prvo
    pick = None
    for v in versions:
        f = next((x for x in v["files"] if x["filename"].endswith(".mrpack")), None)
        if f:
            pick = (v, f)
            break
    if not pick:
        raise RuntimeError("ovaj modpack nema verziju koju launcher može instalirati"
                           + (f" za {version}" if version else ""))
    v, f = pick
    say = progress or (lambda *a: None)
    say(f"Skidam {hit['title']} {v.get('version_number', '')}…", 0, 1)
    pack_file = CACHE / "modpacks" / re.sub(r'[<>:"/\\|?*]', "_", f["filename"])
    if not pack_file.exists() or (f.get("hashes", {}).get("sha1") and _sha1(pack_file) != f["hashes"]["sha1"]):
        _download_ok(f["url"], pack_file)

    with zipfile.ZipFile(pack_file) as z:
        idx = json.loads(z.read("modrinth.index.json"))
        deps = idx.get("dependencies", {})
        mc = deps.get("minecraft")
        if not mc:
            raise RuntimeError("modpack ne kaže za koju je verziju Minecrafta")
        lid, lver = "vanilla", None
        for key, l in MRPACK_LOADERS.items():
            if key in deps:
                lid, lver = l, deps[key]
                break
        slug = hit.get("slug") or pid
        root = MODPACK_DIR / slug
        root.mkdir(parents=True, exist_ok=True)

        files = [x for x in idx.get("files", []) if (x.get("env") or {}).get("client") != "unsupported"]
        total = len(files) + 1
        done = [0]

        # druga verzija istog modpacka: skloni stare modove koji više nisu u paketu
        keep = {_safe_join(root, x["path"]) for x in files}
        for sub in ("mods", "resourcepacks", "shaderpacks"):
            d = root / sub
            if d.is_dir():
                for old_f in d.iterdir():
                    if old_f.is_file() and old_f.resolve() not in keep and old_f.suffix in (".jar", ".zip", ".part"):
                        try:
                            old_f.unlink()
                        except Exception:
                            pass

        def fetch(entry):
            dest = _safe_join(root, entry["path"])
            want = (entry.get("hashes") or {}).get("sha1")
            if dest.exists() and (not want or _sha1(dest) == want):
                pass
            else:
                err = RuntimeError("nema linka za skidanje")
                for url in entry.get("downloads", []):
                    try:
                        tmp = dest.with_name(dest.name + ".part")

                        def get_one(url=url, tmp=tmp):
                            download(url, tmp)
                            if want and _sha1(tmp) != want:
                                tmp.unlink(missing_ok=True)
                                raise RuntimeError("oštećen fajl")
                        _retry(get_one, tries=3)
                        _retry(lambda: os.replace(tmp, dest))
                        err = None
                        break
                    except Exception as e:
                        err = e
                if err:
                    raise RuntimeError(f"ne mogu skinuti {Path(entry['path']).name}: {err}")
            done[0] += 1
            say(f"Modovi {done[0]}/{len(files)}", done[0], total)

        with ThreadPoolExecutor(max_workers=8) as ex:
            list(ex.map(fetch, files))

        # overrides pa client-overrides (client ima prednost)
        for prefix in ("overrides/", "client-overrides/"):
            for name in z.namelist():
                if not name.startswith(prefix) or name.endswith("/"):
                    continue
                try:
                    dest = _safe_join(root, name[len(prefix):])
                    dest.parent.mkdir(parents=True, exist_ok=True)

                    def write(name=name, dest=dest):
                        with z.open(name) as src, open(dest, "wb") as out:
                            shutil.copyfileobj(src, out)
                    _retry(write, tries=3)
                except Exception:
                    pass        # jedan config koji ne može da se upiše ne smije srušiti cijelu instalaciju
    say("Modpack spreman ✓", total, total)
    rec = {"id": pid, "slug": slug, "title": hit["title"], "icon": hit.get("icon_url"),
           "author": hit.get("author", ""), "mc": mc, "loader": lid, "loader_version": lver,
           "pack_version": v.get("version_number", ""), "pack_version_id": v.get("id"), "dir": str(root),
           "files": len(files), "installed": time.time()}
    try:
        (root / ".felyx_pack.json").write_text(json.dumps(rec), encoding="utf-8")
    except Exception:
        pass
    return rec


def recover_modpacks(cfg):
    """Vrati u listu modpackove koji su skinuti u .felyx/modpacks, a nisu zapisani u postavkama."""
    import zipfile
    packs = cfg.setdefault("modpacks", {})
    known = set()
    for r in list(packs.values()):
        try:
            known.add(str(Path(r["dir"]).resolve()))
        except Exception:
            pass
    if not MODPACK_DIR.is_dir():
        return 0
    cached = []
    for mp in (CACHE / "modpacks").glob("*.mrpack") if (CACHE / "modpacks").is_dir() else []:
        try:
            with zipfile.ZipFile(mp) as z:
                cached.append(json.loads(z.read("modrinth.index.json")))
        except Exception:
            pass
    added = 0
    for d in MODPACK_DIR.iterdir():
        if not d.is_dir() or str(d.resolve()) in known:
            continue
        rec = None
        meta = d / ".felyx_pack.json"
        if meta.exists():
            try:
                rec = json.loads(meta.read_text(encoding="utf-8"))
                rec["dir"] = str(d)
            except Exception:
                rec = None
        if not rec:
            # stariji download bez zapisa: prepoznaj ga po .mrpack fajlu u kešu
            for idx in cached:
                fl = [x for x in idx.get("files", []) if (x.get("env") or {}).get("client") != "unsupported"]
                if not fl or not all((d / x["path"]).exists() for x in fl[:5]):
                    continue
                deps = idx.get("dependencies", {})
                lid, lver = "vanilla", None
                for key, l in MRPACK_LOADERS.items():
                    if key in deps:
                        lid, lver = l, deps[key]
                        break
                if not deps.get("minecraft"):
                    continue
                rec = {"id": "local:" + d.name, "slug": d.name, "title": idx.get("name") or d.name, "icon": None,
                       "author": "", "mc": deps["minecraft"], "loader": lid, "loader_version": lver,
                       "pack_version": idx.get("versionId", ""), "pack_version_id": None, "dir": str(d),
                       "files": len(fl), "installed": d.stat().st_mtime}
                break
        if rec and rec.get("id") and rec.get("mc"):
            packs[rec["id"]] = rec
            added += 1
    return added


def modpack_banner(pid):
    """Najveća slika modpacka sa Modrinth-a: istaknuta (featured) iz galerije, inače prva."""
    try:
        d = cached_json(f"https://api.modrinth.com/v2/project/{pid}", f"mr_proj_{pid}.json", max_age=86400)
    except Exception:
        return None
    gal = d.get("gallery") or []
    gal = sorted(gal, key=lambda g: (not g.get("featured"), g.get("ordering", 0)))
    for g in gal:
        u = g.get("raw_url") or g.get("url")
        if u:
            return u
    return None


def modpack_instance(rec):
    return {"name": rec["title"], "version": rec["mc"], "loader": rec["loader"],
            "loader_version": rec.get("loader_version"), "dir": rec["dir"], "is_version": True,
            "modpack": rec["id"]}


def time_ago(ts):
    if not ts:
        return "nikad"
    d = int(time.time() - ts)
    if d < 60:
        return "upravo"
    if d < 3600:
        return f"pre {d // 60} min"
    if d < 86400:
        return f"pre {d // 3600}h"
    return f"pre {d // 86400} dana"


def fmt_num(n):
    if n >= 1_000_000:
        return f"{n / 1_000_000:.0f}M"
    if n >= 1_000:
        return f"{n / 1_000:.0f}K"
    return str(n)


def font(size=13, bold=False):
    return ctk.CTkFont(family="Segoe UI", size=size, weight="bold" if bold else "normal")


def accent_button(parent, text, command, **kw):
    h = kw.get("height", 32)
    b = ctk.CTkButton(
        parent, text=text, command=command, fg_color=ACCENT, hover_color=ACCENT_HOVER, hover=False,
        text_color=ON_ACCENT, corner_radius=kw.pop("radius", min(R, h // 2)),
        font=font(kw.pop("size", 13), True), **kw
    )
    # hover: glatko zasvetli umesto naglog skoka boje
    return hover_glow(b, fg_color=lambda c: _mix(c, ACCENT_HOVER, 0.9))


def emerald_button(parent, text, command, **kw):
    h = kw.get("height", 32)
    b = ctk.CTkButton(
        parent, text=text, command=command, fg_color=EMERALD, hover_color=EMERALD_HOVER, hover=False,
        text_color=ON_EMERALD, corner_radius=kw.pop("radius", min(R, h // 2)),
        font=font(kw.pop("size", 13), True), **kw
    )
    return hover_glow(b, fg_color=lambda c: _mix(c, EMERALD_HOVER, 0.9))


def nav_icon(kind, color, size=20):
    """Ikonice za meni, nacrtane u istoj veličini i debljini (zato je tekst u liniji)."""
    from PIL import ImageDraw
    S = 4
    n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = _rgb(color) + (255,)
    w = int(1.9 * S)
    m = 2.5 * S

    def L(pts):
        d.line(pts, fill=col, width=w, joint="curve")
        for x, y in (pts[0], pts[-1]):
            d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=col)
    if kind == "home":
        L([(m, n * .48), (n / 2, m), (n - m, n * .48)])
        L([(n * .22, n * .40), (n * .22, n - m), (n * .78, n - m), (n * .78, n * .40)])
        d.rounded_rectangle((n * .42, n * .62, n * .58, n - m), radius=S, fill=col)
    elif kind == "versions":
        for k, yy in enumerate((.30, .50, .70)):
            cy = n * yy
            pts = [(m, cy), (n / 2, cy - n * .17), (n - m, cy), (n / 2, cy + n * .17), (m, cy)]
            if k == 0:
                L(pts)
            else:
                L([(m, cy), (n / 2, cy + n * .17), (n - m, cy)])
    elif kind == "mods":
        g = n * .1
        a = (n - 2 * m - g) / 2
        for ix in range(2):
            for iy in range(2):
                x0, y0 = m + ix * (a + g), m + iy * (a + g)
                d.rounded_rectangle((x0, y0, x0 + a, y0 + a), radius=2 * S, outline=col, width=w)
    elif kind == "modpacks":
        c = n / 2
        top, mid, bot = m, n * .36, n - m
        L([(c, top), (n - m, n * .27), (n - m, n * .73), (c, bot), (m, n * .73), (m, n * .27), (c, top)])
        L([(m, n * .27), (c, n * .46), (n - m, n * .27)])
        L([(c, n * .46), (c, bot)])
    elif kind == "skin":
        r = n * .19
        d.ellipse((n / 2 - r, m, n / 2 + r, m + 2 * r), outline=col, width=w)
        d.arc((n * .16, n * .56, n * .84, n * 1.3), 180, 360, fill=col, width=w)
    elif kind == "settings":
        c = n / 2
        for i in range(8):
            a = i * math.pi / 4
            x, y = c + math.cos(a) * n * .36, c + math.sin(a) * n * .36
            d.ellipse((x - n * .09, y - n * .09, x + n * .09, y + n * .09), fill=col)
        d.ellipse((c - n * .32, c - n * .32, c + n * .32, c + n * .32), fill=col)
        d.ellipse((c - n * .13, c - n * .13, c + n * .13, c + n * .13), fill=(0, 0, 0, 0))
    elif kind == "worlds":
        c = n / 2
        r = n / 2 - m
        d.ellipse((c - r, c - r, c + r, c + r), outline=col, width=w)
        d.ellipse((c - r * .45, c - r, c + r * .45, c + r), outline=col, width=w)
        L([(c - r, c), (c + r, c)])
    return im.resize((size, size), getattr(Image, "Resampling", Image).LANCZOS)


def ghost_button(parent, text, command, **kw):
    h = kw.get("height", 32)
    b = ctk.CTkButton(
        parent, text=text, command=command, fg_color=PANEL_2, hover_color=BORDER, hover=False,
        text_color=TEXT, border_width=1, border_color=BORDER, corner_radius=kw.pop("radius", min(R, h // 2)),
        font=font(kw.pop("size", 13)), **kw
    )
    return hover_glow(b, border_color=lambda c: ACCENT, fg_color=lambda c: _mix(c, ACCENT, 0.16))


def open_folder(path):
    """Otvori folder u Exploreru / Finderu / file manageru (napravi ga ako još ne postoji)."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    if sys.platform.startswith("win"):
        os.startfile(str(path))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def ago(ts):
    """'Danas', 'Jučer', 'Prije 3 dana'…"""
    d = (time.mktime(time.localtime()[:3] + (0, 0, 0, 0, 0, -1)) - time.mktime(time.localtime(ts)[:3] + (0, 0, 0, 0, 0, -1))) / 86400
    d = int(round(d))
    if d <= 0:
        return "Danas"
    if d == 1:
        return "Jučer"
    if d < 30:
        return f"Prije {d} dana"
    return time.strftime("%d.%m.%Y.", time.localtime(ts))


def fmt_duration(sec):
    sec = int(sec)
    h, m = sec // 3600, (sec % 3600) // 60
    if h:
        return f"{h}h {m:02d}m"
    return f"{max(m, 1)}m"


def hero_image(path, w, h, ctrl_h):
    """Slika preko cijele pločice (cover), blagi sjaj i donji dio koji se utapa u panel ispod dugmadi."""
    from PIL import ImageDraw
    from PIL import ImageFilter
    src = Image.open(path).convert("RGB")
    size = (w * 2, h * 2)
    lanczos = getattr(Image, "Resampling", Image).LANCZOS
    src_ar, dst_ar = src.width / max(1, src.height), size[0] / max(1, size[1])
    if src_ar < dst_ar * 0.8:
        # kvadratna slika u širokoj pločici: cijela slika desno, iza nje ista slika razlivena lijevo
        im = ImageOps.fit(src, size, lanczos, centering=(0.5, 0.5))
        im = im.filter(ImageFilter.GaussianBlur(size[1] // 14))
        im = ImageEnhance.Brightness(im).enhance(0.6)
        fh = size[1]
        fw = int(fh * src_ar)
        fg = src.resize((fw, fh), lanczos)
        fade = Image.linear_gradient("L").rotate(90, expand=True).resize((fw, fh))   # lijevo 0 -> desno 255
        fade = fade.point(lambda p: min(255, int(p * 2.6)))
        im.paste(fg, (size[0] - fw, 0), fade)
    else:
        im = ImageOps.fit(src, size, lanczos, centering=(0.5, 0.45))
    im = ImageEnhance.Brightness(im).enhance(0.92)
    W, H = size
    violet = Image.new("RGB", size, _rgb(ACCENT))
    im = Image.blend(im, violet, 0.02)
    glow = ImageOps.invert(Image.radial_gradient("L")).resize(size).point(lambda p: int(p * 0.07))
    im = Image.composite(violet, im, glow)
    # slika ide do samog dna pločice; donji dio se samo zatamni da naslov i dugmad budu čitljivi
    mask = Image.new("L", size, 0)
    d = ImageDraw.Draw(mask)
    y0 = int(H * 0.38)
    for y in range(y0, H):
        t = (y - y0) / max(1, H - y0)
        d.line([(0, y), (W, y)], fill=int(255 * 0.82 * (t ** 1.5)))
    # lijeva strana malo tamnija da tekst iskoči
    side = ImageOps.invert(Image.linear_gradient("L").rotate(90, expand=True)).resize(size).point(lambda p: int(p * 0.38))
    from PIL import ImageChops
    mask = ImageChops.lighter(mask, side)
    im = Image.composite(Image.new("RGB", size, _rgb(PANEL)), im, mask)
    return round_corners(im, 36, PANEL)


def lift_card(f, pady=5, rise=3):
    """Kartica se blago podigne kad pređeš mišem (gore manji razmak, dole veći), uz svetliju pozadinu."""
    # ranije se red i pomjerao (pack pady), što preraspoređuje cijelu listu na svaki hover -> trzanje
    return hover_glow(f, fg_color=lambda c: _mix(c, PANEL_2, 0.9))


def build_in_chunks(owner, items, build_one, attr="_chunk_tok", budget=0.010):
    """Pravi redove liste u malim komadima (~10 ms), da prozor i animacije ne zastanu."""
    tok = object()
    setattr(owner, attr, tok)
    it = iter(enumerate(items))

    def step():
        if getattr(owner, attr, None) is not tok:
            return
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < budget:
            try:
                i, x = next(it)
            except StopIteration:
                return
            try:
                build_one(i, x)
            except Exception:
                pass
        try:
            owner.after(1, step)
        except Exception:
            pass
    step()


def card(parent, **kw):
    f = ctk.CTkFrame(parent, fg_color=PANEL, border_width=1, border_color=BORDER,
                     corner_radius=kw.pop("radius", 18), **kw)
    # kartica dobije bijeli obrub kad pređeš mišem preko nje
    return hover_glow(f, border_color=lambda c: _mix(c, ACCENT, 0.8))


def _rgb(hex_color):
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def glass_grade(im, radius=0):
    """'Glass' izgled za slike: blagi sjaj, donji dio se utapa u panel, zaobljeni uglovi."""
    from PIL import ImageDraw
    w, h = im.size
    violet = Image.new("RGB", (w, h), _rgb(ACCENT))
    im = Image.blend(im, violet, 0.02)
    glow = ImageOps.invert(Image.radial_gradient("L")).resize((w, h))
    glow = glow.point(lambda p: int(p * 0.08))
    im = Image.composite(violet, im, glow)
    fade = Image.linear_gradient("L").resize((w, h)).point(lambda p: int(max(0, p - 110) * 1.6))
    im = Image.composite(Image.new("RGB", (w, h), _rgb(PANEL)), im, fade)
    if radius:
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
        bg = Image.new("RGB", (w, h), _rgb(PANEL))
        bg.paste(im, (0, 0), mask)
        im = bg
    return im


def set_icon(label, im):
    """Postavi sliku na label bez sivih traka sa strane (CTkLabel dodaje razmak kad ima zaobljene uglove)."""
    label.configure(image=im, text="", fg_color="transparent", corner_radius=0)


def round_corners(im, radius, bg=None):
    """Zaobli uglove slike (za ikonice modova i vijesti)."""
    from PIL import ImageDraw
    im = im.convert("RGB")
    w, h = im.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    out = Image.new("RGB", (w, h), _rgb(bg or PANEL))
    out.paste(im, (0, 0), mask)
    return out


# ---------- Izgled prozora (title bar u temi) ----------
ICON_FILE = BASE / "felyx_v1.ico"


def _colorref(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b << 16) | (g << 8) | r


def logo_image():
    """FELYX logo (providna pozadina), ugrađen u kod."""
    import base64, io
    return Image.open(io.BytesIO(base64.b64decode(FELYX_LOGO_B64))).convert("RGBA")


def make_icon():
    """FELYX ikonica za prozor i taskbar (pravi se jednom)."""
    if ICON_FILE.exists():
        return ICON_FILE
    try:
        BASE.mkdir(parents=True, exist_ok=True)
        from PIL import ImageDraw
        ico = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        mask = Image.new("L", (512, 512), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, 511, 511), radius=110, fill=255)
        ico.paste((7, 7, 8, 255), (0, 0), mask)
        ico.alpha_composite(logo_image().resize((476, 476), Image.LANCZOS), (18, 18))
        ico.save(ICON_FILE, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    except Exception:
        return None
    return ICON_FILE


def style_window(win):
    """Windows: obojen title bar (Win 11), tamna tema i naša ikonica za svaki prozor."""
    if os.name != "nt":
        return

    def apply():
        try:
            import ctypes
            win.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(win.winfo_id()) or win.winfo_id()
            dwm = ctypes.windll.dwmapi

            def set_attr(attr, value):
                v = ctypes.c_int(value)
                dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), ctypes.sizeof(v))

            set_attr(20, 1)                   # tamni title bar (Win 10/11)
            set_attr(35, _colorref(PANEL))    # boja title bara (Win 11)
            set_attr(36, _colorref(ACCENT))    # boja naslova (Win 11)
            set_attr(34, _colorref(BORDER))   # boja ivice prozora (Win 11)
            set_attr(33, 2)                   # zaobljeni uglovi (Win 11)
        except Exception:
            pass
        icon = make_icon()
        if icon:
            try:
                win.iconbitmap(str(icon))
            except Exception:
                pass

    # CustomTkinter sam menja ikonicu i title bar posle ~200ms, zato idemo posle njega
    win.after(10, apply)
    win.after(300, apply)


def brand_game_window(proc, label=None):
    """Windows: Minecraft prozor dobije FELYX ikonicu (naslovna traka + taskbar) i naslov 'FELYX • Minecraft ...'.
    Igra sama mijenja naslov (ulazak u svijet, server...), pa se provjerava svakih par sekundi dok igra radi."""
    if os.name != "nt":
        return
    try:
        import ctypes
        from ctypes import wintypes
        icon = make_icon()
        if not icon:
            return
        u32 = ctypes.windll.user32
        LRESULT = ctypes.c_ssize_t
        u32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u32.SendMessageW.restype = LRESULT
        u32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        u32.LoadImageW.restype = wintypes.HANDLE
        u32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
        u32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u32.SetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPCWSTR]
        u32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        u32.IsWindowVisible.argtypes = [wintypes.HWND]
        u32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
        u32.GetWindow.restype = wintypes.HWND
        set_cls = getattr(u32, "SetClassLongPtrW", None) or u32.SetClassLongW
        set_cls.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
        set_cls.restype = ctypes.c_ssize_t
        WM_SETICON, WM_GETICON, ICON_SMALL, ICON_BIG = 0x80, 0x7F, 0, 1
        LR_LOADFROMFILE, IMAGE_ICON = 0x10, 1
        sm = u32.GetSystemMetrics
        small = u32.LoadImageW(None, str(icon), IMAGE_ICON, sm(49), sm(50), LR_LOADFROMFILE)
        big = u32.LoadImageW(None, str(icon), IMAGE_ICON, max(48, sm(11)), max(48, sm(12)), LR_LOADFROMFILE)
        if not small and not big:
            return
        EnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        PREFIX = "FELYX \u2022 "

        def game_windows():
            found = []

            def cb(hwnd, _l):
                pid = wintypes.DWORD()
                u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value == proc.pid and u32.IsWindowVisible(hwnd) and not u32.GetWindow(hwnd, 4):   # 4 = GW_OWNER
                    found.append(hwnd)
                return True
            u32.EnumWindows(EnumProc(cb), 0)
            return found

        while proc.poll() is None:
            for hwnd in game_windows():
                try:
                    if big and u32.SendMessageW(hwnd, WM_GETICON, ICON_BIG, 0) != big:
                        u32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, big)
                        set_cls(hwnd, -14, big)          # GCLP_HICON
                    if small and u32.SendMessageW(hwnd, WM_GETICON, ICON_SMALL, 0) != small:
                        u32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, small)
                        set_cls(hwnd, -34, small)        # GCLP_HICONSM
                    n = u32.GetWindowTextLengthW(hwnd)
                    buf = ctypes.create_unicode_buffer(n + 1)
                    u32.GetWindowTextW(hwnd, buf, n + 1)
                    title = buf.value
                    if title and not title.startswith(PREFIX):
                        u32.SetWindowTextW(hwnd, PREFIX + title)
                except Exception:
                    pass
            time.sleep(1.5)
    except Exception:
        pass


def set_app_id():
    """Da taskbar pokaže ikonicu launchera, a ne Python ikonicu."""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("felyx.launcher.app")
        except Exception:
            pass


def hide_console():
    """Sakrij crni py.exe prozor da se na taskbaru ne vidi Python ikonica (greške ga opet pokažu)."""
    if os.name == "nt":
        try:
            import ctypes
            h = ctypes.windll.kernel32.GetConsoleWindow()
            if h:
                ctypes.windll.user32.ShowWindow(h, 0)
        except Exception:
            pass


def show_console():
    if os.name == "nt":
        try:
            import ctypes
            h = ctypes.windll.kernel32.GetConsoleWindow()
            if h:
                ctypes.windll.user32.ShowWindow(h, 5)
        except Exception:
            pass


def taskbar_icon(win):
    """Prozor bez okvira (loading ekran) dobije svoje dugme na taskbaru s FELYX ikonicom.
    CustomTkinter/Tk zna poslije par stotina ms ponovo postaviti stil prozora i maknuti dugme,
    zato se ovo ponavlja nekoliko puta dok se prozor ne smiri."""
    if os.name != "nt":
        return

    def apply():
        try:
            import ctypes
            from ctypes import wintypes
            u = ctypes.windll.user32
            if not win.winfo_exists():
                return
            win.update_idletasks()
            hwnd = u.GetParent(win.winfo_id()) or win.winfo_id()
            GWL_EXSTYLE, GWLP_HWNDPARENT = -20, -8
            WS_EX_APPWINDOW, WS_EX_TOOLWINDOW = 0x00040000, 0x00000080
            get_ptr = getattr(u, "GetWindowLongPtrW", u.GetWindowLongW)
            set_ptr = getattr(u, "SetWindowLongPtrW", u.SetWindowLongW)
            get_ptr.restype = ctypes.c_void_p
            get_ptr.argtypes = [wintypes.HWND, ctypes.c_int]
            set_ptr.restype = ctypes.c_void_p
            set_ptr.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
            changed = False
            # skriveni glavni prozor kao "vlasnik" zna sakriti dugme: oslobodi loading ekran od njega
            if get_ptr(hwnd, GWLP_HWNDPARENT):
                set_ptr(hwnd, GWLP_HWNDPARENT, None)
                changed = True
            style = int(get_ptr(hwnd, GWL_EXSTYLE) or 0)
            want = (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
            if want != style:
                set_ptr(hwnd, GWL_EXSTYLE, want)
                changed = True
            icon = make_icon()
            if icon:
                u.LoadImageW.restype = ctypes.c_void_p
                for which, size in ((0, 16), (1, 32)):   # ICON_SMALL, ICON_BIG
                    h = u.LoadImageW(None, str(icon), 1, size, size, 0x10)   # IMAGE_ICON, LR_LOADFROMFILE
                    if h:
                        u.SendMessageW(wintypes.HWND(hwnd), 0x0080, which, ctypes.c_void_p(h))   # WM_SETICON
            if changed:
                # SWP_NOSIZE|NOMOVE|NOZORDER|NOACTIVATE|FRAMECHANGED, pa sakrij/pokaži da taskbar doda dugme
                u.SetWindowPos(wintypes.HWND(hwnd), None, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020)
                u.ShowWindow(wintypes.HWND(hwnd), 0)
                u.ShowWindow(wintypes.HWND(hwnd), 8)   # SW_SHOWNA
        except Exception:
            pass

    apply()
    for ms in (150, 400, 800, 1500, 3000):
        try:
            win.after(ms, apply)
        except Exception:
            pass


# ---------- Glavna aplikacija ----------
# ---------- Discord status (Rich Presence) ----------
class DiscordRPC:
    """Pokazuje na Discordu da koristiš Felyx / šta igraš. Radi u svom threadu, nikad ne koči launcher.
    Ako Discord nije upaljen, tiho pokušava ponovo na 15 s."""

    PAGES = {"home": "Početna", "versions": "Bira verziju", "mods": "Pregleda modove",
             "modpacks": "Pregleda modpackove", "skin": "Bira skin", "settings": "U podešavanjima"}

    def __init__(self):
        self.app_id = DISCORD_APP_ID
        self.session_start = int(time.time())   # tajmer u meniju broji od paljenja launchera
        self.in_game = False
        self.enabled = False
        self.state = None          # poslednji status koji treba da se prikaže
        self.status = "isključen"  # za prikaz u Podešavanjima
        self._wake = threading.Event()
        self._stop = False
        self._thread = None

    def configure(self, enabled, app_id=DISCORD_APP_ID):
        app_id = DISCORD_APP_ID
        changed = app_id != self.app_id
        self.enabled, self.app_id = bool(enabled), app_id
        if self.enabled and (self._thread is None or not self._thread.is_alive()):
            self._stop = False
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()
        if changed:
            self._reconnect = True
        self._wake.set()

    def set(self, **presence):
        self.state = presence
        self._wake.set()

    def idle(self, player, page="home", reset=False):
        """U meniju launchera. Tajmer ne kreće ispočetka pri promeni stranice."""
        if reset or self.in_game:
            self.session_start = int(time.time())
        self.in_game = False
        self.player = player
        self.set(details="U meniju", state=f"{self.PAGES.get(page, 'Početna')} · {player}", start=self.session_start)

    def page(self, page):
        if not self.in_game:
            self.idle(getattr(self, "player", "Igrač"), page)

    def playing(self, title, started):
        self.in_game = True
        self.set(details=f"Igra {title}", state="Minecraft: Java Edition", start=int(started))

    def shutdown(self):
        self._stop = True
        self._wake.set()

    def _run(self):
        import asyncio
        asyncio.set_event_loop(asyncio.new_event_loop())
        try:
            from pypresence import Presence
        except ImportError:
            self.status = "instaliram pypresence…"
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "pypresence"],
                           capture_output=True,
                           creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            try:
                from pypresence import Presence
            except ImportError:
                self.status = "ne mogu da instaliram pypresence"
                return
        rpc, shown, connected_id = None, None, None
        last_push = 0
        self._reconnect = False
        while not self._stop:
            try:
                if not self.enabled or self._reconnect:
                    if rpc:
                        try:
                            rpc.clear()
                            rpc.close()
                        except Exception:
                            pass
                    rpc, shown, connected_id = None, None, None
                    self._reconnect = False
                    if not self.enabled:
                        self.status = "isključen"
                        self._wake.wait()
                        self._wake.clear()
                        continue
                if rpc is None:
                    rpc = Presence(self.app_id)
                    rpc.connect()
                    connected_id = self.app_id
                    self.status = "povezan ✓"
                    shown = None
                # pošalji ponovo i na svakih 60 s, da status nikad ne nestane
                if self.state and (self.state != shown or time.time() - last_push > 60):
                    st = self.state
                    rpc.update(details=st["details"][:128], state=st["state"][:128], start=st["start"],
                               large_image="felyx", large_text=f"{APP_NAME} {APP_VERSION}")
                    shown, last_push = dict(st), time.time()
                self._wake.wait(15)
                self._wake.clear()
            except Exception as e:
                name = e.__class__.__name__
                self.status = ("Discord nije upaljen" if name in ("DiscordNotFound", "InvalidPipe", "ConnectionRefusedError",
                                                                  "FileNotFoundError", "PipeClosed")
                               else f"greška ({name})")
                try:
                    if rpc:
                        rpc.close()
                except Exception:
                    pass
                rpc, shown = None, None   # pokušaj ponovo za 15 s (npr. kad se Discord ponovo upali)
                self._wake.wait(15)
                self._wake.clear()
        if rpc:
            try:
                rpc.clear()
                rpc.close()
            except Exception:
                pass


# ---------- Loading ekran ----------
def _mix(c1, c2, t):
    """Pomeša dve hex boje (t=0 -> c1, t=1 -> c2)."""
    a, b = _rgb(c1), _rgb(c2)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _ease_out(t):
    """Glatko usporavanje na kraju animacije (0..1 -> 0..1)."""
    return 1 - (1 - t) ** 3


def _ease_in_out(t):
    return 3 * t * t - 2 * t * t * t


# ---------- Animacije (hover, progress trake) ----------
def _plain_color(c):
    """CTk boja -> '#rrggbb' ili None (transparent / imenovane boje)."""
    if isinstance(c, (tuple, list)):
        c = c[-1]
    if isinstance(c, str) and c.startswith("#") and len(c) == 7:
        return c
    return None


def hover_glow(widget, dur=0.16, **props):
    """Glatki hover: kad pređeš mišem, zadate boje (border_color, fg_color…) se pretope u svetliju
    verziju i nazad. props: ime -> funkcija(osnovna_boja) koja vraća boju na hoveru."""
    on_k = props.pop("_on_k", None)
    st = {"k": 0.0, "dir": 0, "job": None, "base": {}, "poll": None}

    def inside():
        try:
            x, y = widget.winfo_pointerxy()
            wx, wy = widget.winfo_rootx(), widget.winfo_rooty()
            return wx <= x < wx + widget.winfo_width() and wy <= y < wy + widget.winfo_height()
        except Exception:
            return False

    def paint():
        e = _ease_in_out(st["k"])
        for name, (base, hot) in st["base"].items():
            widget.configure(**{name: _mix(base, hot, e)})
        if on_k:
            on_k(e)

    def tick():
        st["job"] = None
        if getattr(widget, "_anim_lock", False):
            st["k"], st["dir"] = 0.0, 0
            return
        st["k"] = max(0.0, min(1.0, st["k"] + st["dir"] * 0.016 / dur))
        try:
            paint()
        except Exception:
            return
        if (st["dir"] > 0 and st["k"] < 1) or (st["dir"] < 0 and st["k"] > 0):
            st["job"] = widget.after(16, tick)

    def poll():
        # sigurnosna provera: ako miš izađe preko deteta-widgeta, Leave nekad ne stigne
        st["poll"] = None
        if st["dir"] > 0:
            if inside():
                st["poll"] = widget.after(150, poll)
            else:
                go(-1)

    def go(d):
        if getattr(widget, "_anim_lock", False):
            return
        if d > 0 and st["k"] <= 0.0:
            st["base"] = {}
            for name, fn in props.items():
                try:
                    base = _plain_color(widget.cget(name))
                    hot = _plain_color(fn(base)) if base else None
                except Exception:
                    base = hot = None
                if base and hot:
                    st["base"][name] = (base, hot)
        if not st["base"]:
            return
        st["dir"] = d
        if st["job"] is None:
            tick()
        if d > 0 and st["poll"] is None:
            st["poll"] = widget.after(150, poll)

    try:
        widget.bind("<Enter>", lambda e: go(1), add="+")
        widget.bind("<Leave>", lambda e: widget.after(15, lambda: go(1 if inside() else -1)), add="+")
    except Exception:
        pass
    return widget


GREEN = "#22c55e"


def _fade_targets(w):
    """Sve boje u kartici i njenoj djeci koje se mogu glatko upaliti: [(widget, osobina, krajnja boja)]."""
    out = []
    stack = [w]
    while stack and len(out) < 60:
        x = stack.pop()
        if isinstance(x, ctk.CTkLabel):
            props = ("text_color",)
        elif isinstance(x, ctk.CTkButton):
            props = ("fg_color", "text_color", "border_color")
        elif isinstance(x, ctk.CTkFrame):
            props = ("fg_color", "border_color")
        else:
            props = ()
        for pr in props:
            try:
                c = _plain_color(x.cget(pr))
            except Exception:
                c = None
            if c:
                out.append((x, pr, c))
        try:
            stack.extend(x.winfo_children())
        except Exception:
            pass
    return out


def float_in(w, delay=0, dx=26, dur=0.3, pad=(8, 8), manager="pack"):
    """Red/kartica se glatko pojavi: pozadina, obrub i tekst se pretope iz pozadine (stagger preko delay u ms).
    U dugim listama (pack) nema klizanja: pomjeranje reda tjera Tk da preraspoređuje cijelu listu
    svakih 16 ms, a to je bio glavni razlog trzanja. Klizi samo u malim gridovima."""
    if manager == "pack":
        dx = 0
    try:
        w._anim_lock = True
        cfg = w.pack_configure if manager == "pack" else w.grid_configure
        if dx:
            cfg(padx=(pad[0] + dx, pad[1]))
    except Exception:
        return
    st = {"t0": None, "tg": None, "bg": _solid_bg(w.master)}
    own = []
    for pr in ("fg_color", "border_color"):
        try:
            c = _plain_color(w.cget(pr))
        except Exception:
            c = None
        if c:
            own.append((w, pr, c))
            w.configure(**{pr: st["bg"]})       # odmah sakrij samu karticu, da ne bljesne

    def prepare():
        # djeca se prave poslije poziva, zato boje pokupi tek kad su sva tu
        try:
            if not w.winfo_exists():
                return
            st["tg"] = own + [t for t in _fade_targets(w) if t[0] is not w]
            for x, pr, _c in st["tg"]:
                x.configure(**{pr: st["bg"]})
        except Exception:
            st["tg"] = []
        w.after(max(1, int(delay)), tick)

    def tick():
        try:
            if not w.winfo_exists():
                return
            if st["t0"] is None:
                st["t0"] = time.perf_counter()
            k = _ease_out(min(1.0, (time.perf_counter() - st["t0"]) / dur))
            if dx:
                cfg(padx=(pad[0] + int(dx * (1 - k)), pad[1]))
            for x, pr, c in st["tg"]:
                x.configure(**{pr: _mix(st["bg"], c, k) if k < 1.0 else c})
            if k < 1.0:
                w.after(24, tick)
            else:
                w._anim_lock = False
        except Exception:
            try:
                for x, pr, c in st["tg"] or ():
                    x.configure(**{pr: c})
                w._anim_lock = False
            except Exception:
                pass
    w.after_idle(prepare)


def press_flash(btn, dur=0.22):
    """Klik na dugme: kratki bljesak (posvijetli pa se vrati)."""
    try:
        if getattr(btn, "_anim_lock", False) or btn.cget("state") == "disabled":
            return
        base = _plain_color(btn.cget("fg_color"))
    except Exception:
        return
    if not base or getattr(btn, "_flashing", False):
        return
    hot = _mix(base, "#ffffff", 0.22)
    btn._flashing = True
    t0 = time.perf_counter()

    def tick():
        try:
            if not btn.winfo_exists():
                return
            raw = min(1.0, (time.perf_counter() - t0) / dur)
            k = math.sin(raw * math.pi)          # 0 -> 1 -> 0
            if getattr(btn, "_anim_lock", False):
                btn._flashing = False
                return
            btn.configure(fg_color=_mix(base, hot, k) if raw < 1.0 else base)
            if raw < 1.0:
                btn.after(16, tick)
            else:
                btn._flashing = False
        except Exception:
            btn._flashing = False
    tick()


def _install_press_flash():
    """Svako dugme u launcheru dobije bljesak na klik (jednom, za cijeli program)."""
    if getattr(ctk.CTkButton, "_felyx_flash", False):
        return
    orig = ctk.CTkButton.__init__

    def init(self, *a, **k):
        orig(self, *a, **k)
        try:
            self.bind("<Button-1>", lambda e: press_flash(self), add="+")
        except Exception:
            pass
    ctk.CTkButton.__init__ = init
    ctk.CTkButton._felyx_flash = True


_install_press_flash()


def skeleton(parent, n=5, height=74, grid_cols=None):
    """Sive "kartice" koje trepere dok se pravi sadržaj učitava sa interneta."""
    bars = []
    for i in range(n):
        c = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=18, border_width=1, border_color=BORDER, height=height)
        if grid_cols:
            c.grid(row=0, column=i, sticky="ew", padx=6)
        else:
            c.pack(fill="x", padx=8, pady=5)
        c.pack_propagate(False)
        ico = ctk.CTkFrame(c, fg_color=PANEL_2, corner_radius=12, width=height - 26, height=height - 26)
        ico.pack(side="left", padx=13, pady=13)
        col = ctk.CTkFrame(c, fg_color="transparent")
        col.pack(side="left", fill="x", expand=True, padx=(0, 14))
        l1 = ctk.CTkFrame(col, fg_color=PANEL_2, corner_radius=6, height=12, width=150)
        l1.pack(anchor="w", pady=(0, 8))
        l2 = ctk.CTkFrame(col, fg_color=PANEL_2, corner_radius=6, height=10, width=260 if not grid_cols else 80)
        l2.pack(anchor="w")
        bars.append((i, (ico, l1, l2)))
    t0 = time.perf_counter()

    def tick():
        try:
            if not bars[0][1][0].winfo_exists():
                return
        except Exception:
            return
        t = time.perf_counter() - t0
        for i, ws in bars:
            k = (math.sin(t * 4.0 - i * 0.6) + 1) / 2
            col = _mix(PANEL_2, BORDER, k)
            for wd in ws:
                try:
                    wd.configure(fg_color=col)
                except Exception:
                    return
        parent.after(90, tick)
    parent.after(90, tick)


def success_morph(btn, final_text, final_fg=PANEL_2, final_text_color=MUTED, enable=False, command=None):
    """Dugme posle instalacije: pretopi se u zelenu kvačicu, pa smiri u konačno stanje."""
    try:
        btn._anim_lock = True
        start = _plain_color(btn.cget("fg_color")) or ACCENT
        btn.configure(text="✓", text_color="#ffffff", text_color_disabled="#ffffff", state="disabled")
    except Exception:
        return
    t0 = time.perf_counter()

    def tick():
        try:
            if not btn.winfo_exists():
                return
            t = time.perf_counter() - t0
            if t < 0.25:
                btn.configure(fg_color=_mix(start, GREEN, _ease_out(t / 0.25)))
            elif t < 0.85:
                btn.configure(fg_color=GREEN)
            elif t < 1.2:
                k = _ease_in_out((t - 0.85) / 0.35)
                btn.configure(fg_color=_mix(GREEN, final_fg, k), text=final_text,
                              text_color=_mix("#ffffff", final_text_color, k),
                              text_color_disabled=_mix("#ffffff", final_text_color, k))
            else:
                btn.configure(fg_color=final_fg, text=final_text, text_color=final_text_color,
                              text_color_disabled=final_text_color)
                if enable:
                    btn.configure(state="normal", **({"command": command} if command else {}))
                    btn._anim_lock = False
                return
            btn.after(16, tick)
        except Exception:
            pass
    tick()


def window_fade(win, show=True, dur=0.18, dy=10, then=None):
    """Prozor (prijava, biranje verzije) se glatko pojavi/nestane uz malo klizanje."""
    try:
        m = re.search(r"[+-](-?\d+)[+-](-?\d+)$", win.geometry())
        x, y = (int(m.group(1)), int(m.group(2))) if m else (win.winfo_x(), win.winfo_y())
        if show:
            win.attributes("-alpha", 0.0)
    except Exception:
        if then:
            then()
        return
    t0 = time.perf_counter()

    def tick():
        try:
            raw = min(1.0, (time.perf_counter() - t0) / dur)
            k = _ease_out(raw)
            a = k if show else 1 - k
            win.attributes("-alpha", a)
            off = int(dy * (1 - k)) if show else int(dy * k * 0.6)
            win.geometry(f"+{x}+{y + off}")
            if raw < 1.0:
                win.after(14, tick)
            elif then:
                then()
        except Exception:
            if then:
                try:
                    then()
                except Exception:
                    pass
    if show:
        win.geometry(f"+{x}+{y + dy}")
    tick()


def _solid_bg(widget):
    """Prva prava (ne-transparentna) boja pozadine idući ka roditeljima."""
    w = widget
    for _ in range(12):
        if w is None:
            break
        try:
            c = _plain_color(w.cget("fg_color"))
            if c:
                return c
        except Exception:
            pass
        w = getattr(w, "master", None)
    return BG


def _scrollbar_fade(self, show):
    """Tanki scrollbar se pojavi dok skroluješ / držiš miš na njemu, pa sam izbledi."""
    sb = getattr(self, "_scrollbar", None)
    st = getattr(self, "_nyx_sb", None)
    if sb is None or st is None:
        return
    if show:
        if st["hide"] is not None:
            try:
                self.after_cancel(st["hide"])
            except Exception:
                pass
        st["hide"] = self.after(900, lambda: _scrollbar_fade(self, False))
        st["hide_req"] = False
    else:
        st["hide"] = None
        if st["hover"]:
            st["hide"] = self.after(600, lambda: _scrollbar_fade(self, False))
            return
    st["dir"] = 1 if show else -1
    if st["job"] is not None:
        return

    def tick():
        st["job"] = None
        st["k"] = max(0.0, min(1.0, st["k"] + st["dir"] * (0.016 / (0.14 if st["dir"] > 0 else 0.35))))
        try:
            sb.configure(button_color=_mix(st["bg"], st["color"], _ease_in_out(st["k"])))
        except Exception:
            return
        if (st["dir"] > 0 and st["k"] < 1) or (st["dir"] < 0 and st["k"] > 0):
            st["job"] = self.after(16, tick)
    tick()


def _overscroll_bounce(self, canvas, horiz, sign):
    """Na vrhu/dnu liste sadržaj se kratko "odbije" i vrati na mesto."""
    st = self.__dict__.setdefault("_nyx_bounce", {"job": None})
    if st["job"] is not None:
        return
    wid = getattr(self, "_create_window_id", None)
    if wid is None:
        return
    amp = 22 * sign
    t0 = time.perf_counter()

    def place(off):
        if horiz:
            canvas.coords(wid, off, 0)
        else:
            canvas.coords(wid, 0, off)

    def tick():
        st["job"] = None
        t = time.perf_counter() - t0
        if t < 0.09:
            off = amp * _ease_out(t / 0.09)
        elif t < 0.36:
            off = amp * (1 - _ease_in_out((t - 0.09) / 0.27))
        else:
            try:
                place(0)
            except Exception:
                pass
            return
        try:
            place(int(off))
        except Exception:
            return
        st["job"] = self.after(12, tick)
    tick()


def _install_smooth_scroll():
    """Glatko skrolovanje za sve CTkScrollableFrame liste: inercija, scrollbar koji se
    pojavi samo dok skroluješ i "odbijanje" na vrhu/dnu."""
    cls = ctk.CTkScrollableFrame
    if getattr(cls, "_nyx_smooth", False):
        return
    orig = cls._mouse_wheel_all
    orig_init = cls.__init__

    def _init(self, *a, **kw):
        orig_init(self, *a, **kw)
        try:
            sb = self._scrollbar
            color = _plain_color(sb.cget("button_color")) or BORDER
            bg = _plain_color(sb.cget("fg_color")) or _solid_bg(self._parent_frame)
            self._nyx_sb = {"k": 0.0, "dir": 0, "job": None, "hide": None, "hover": False,
                            "color": color, "bg": bg}
            if getattr(self, "_orientation", "vertical") == "horizontal":
                sb.configure(button_color=bg, height=12)
            else:
                sb.configure(button_color=bg, width=12)

            def enter(e):
                self._nyx_sb["hover"] = True
                _scrollbar_fade(self, True)

            def leave(e):
                self._nyx_sb["hover"] = False
                _scrollbar_fade(self, True)
            sb.bind("<Enter>", enter, add="+")
            sb.bind("<Leave>", leave, add="+")
            sb.bind("<B1-Motion>", lambda e: _scrollbar_fade(self, True), add="+")
        except Exception:
            self._nyx_sb = None

    def _valid(self, widget):
        for name in ("_check_if_valid_scroll", "check_if_master_is_canvas"):
            fn = getattr(self, name, None)
            if fn:
                try:
                    return fn(widget)
                except Exception:
                    return False
        return False

    def _smooth_wheel(self, event):
        try:
            if not _valid(self, event.widget):
                return
            canvas = self._parent_canvas
            horiz = getattr(self, "_orientation", "vertical") == "horizontal" or getattr(self, "_shift_pressed", False)
            view = canvas.xview() if horiz else canvas.yview()
            if tuple(view) == (0.0, 1.0):
                return
            region = str(canvas.cget("scrollregion")).split()
            if len(region) != 4:
                return orig(self, event)
            total = float(region[2]) - float(region[0]) if horiz else float(region[3]) - float(region[1])
            if total <= 1:
                return orig(self, event)
            # koliko piksela po "zarezu" točkića
            if sys.platform.startswith("win"):
                px = -(event.delta / 120.0) * 120
            elif sys.platform == "darwin":
                px = -event.delta * 14
            else:
                px = -120 if getattr(event, "num", 5) == 4 else 120
            _scrollbar_fade(self, True)
            st = self.__dict__.setdefault("_nyx_scroll", {"x": None, "y": None, "job": None})
            key = "x" if horiz else "y"
            span = view[1] - view[0]
            top = 1.0 - span
            base = st[key] if st[key] is not None else view[0]
            raw = base + px / total
            if raw < 0 and base <= 0.0005 and view[0] <= 0.0005:
                _overscroll_bounce(self, canvas, horiz, 1)
                return
            if raw > top and base >= top - 0.0005 and view[0] >= top - 0.0005:
                _overscroll_bounce(self, canvas, horiz, -1)
                return
            st[key] = max(0.0, min(top, raw))

            def tick():
                st["job"] = None
                busy = False
                for k in ("x", "y"):
                    tgt = st[k]
                    if tgt is None:
                        continue
                    try:
                        cur = (canvas.xview() if k == "x" else canvas.yview())[0]
                    except Exception:
                        st[k] = None
                        continue
                    diff = tgt - cur
                    if abs(diff * total) < 0.6:
                        (canvas.xview_moveto if k == "x" else canvas.yview_moveto)(tgt)
                        st[k] = None
                        continue
                    (canvas.xview_moveto if k == "x" else canvas.yview_moveto)(cur + diff * 0.33)
                    busy = True
                if busy:
                    try:
                        st["job"] = self.after(16, tick)
                    except Exception:
                        pass

            if st["job"] is None:
                tick()
        except Exception:
            try:
                orig(self, event)
            except Exception:
                pass

    cls.__init__ = _init
    cls._mouse_wheel_all = _smooth_wheel
    cls._nyx_smooth = True


_install_smooth_scroll()


class SmoothProgressBar(ctk.CTkProgressBar):
    """Progress traka koja se glatko puni do nove vrednosti umesto da skače."""

    def set(self, value, *args, **kw):
        st = self.__dict__.setdefault("_sm", {"cur": None, "target": 0.0, "job": None})
        try:
            v = max(0.0, min(1.0, float(value)))
        except Exception:
            return super().set(value, *args, **kw)
        if st["cur"] is None or v < st["cur"] - 0.001 or args or kw:
            # prvo postavljanje ili vraćanje na nulu: odmah
            if st["job"]:
                try:
                    self.after_cancel(st["job"])
                except Exception:
                    pass
                st["job"] = None
            st["cur"] = st["target"] = v
            return super().set(v, *args, **kw)
        st["target"] = v
        if st["job"] is None:
            try:
                st["job"] = self.after(16, self._sm_tick)
            except Exception:
                st["cur"] = v
                super().set(v)

    def _sm_tick(self):
        st = self._sm
        st["job"] = None
        d = st["target"] - st["cur"]
        st["cur"] = st["target"] if abs(d) < 0.003 else st["cur"] + d * 0.2
        try:
            super().set(st["cur"])
        except Exception:
            return
        if st["cur"] != st["target"]:
            st["job"] = self.after(16, self._sm_tick)


SPLASH_BG = CACHE / "splash_bg.jpg"


def make_splash_bg(src_path, size=(500, 500)):
    """Napravi zamućenu, zatamnjenu pozadinu za loading ekran od Minecraft slike (čuva se za sledeći start)."""
    try:
        lanczos = getattr(Image, "Resampling", Image).LANCZOS
        im = Image.open(src_path).convert("RGB")
        im = ImageOps.fit(im, size, lanczos)
        im = im.filter(ImageFilter.GaussianBlur(10))
        im = ImageEnhance.Brightness(im).enhance(0.62)
        im = ImageEnhance.Color(im).enhance(0.75)
        # vinjeta: ivice tamnije, sredina malo svetlija
        from PIL import ImageDraw
        mask = Image.new("L", size, 0)
        ImageDraw.Draw(mask).ellipse((-size[0] * 0.25, -size[1] * 0.2, size[0] * 1.25, size[1] * 1.15), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(size[0] // 6))
        dark = Image.new("RGB", size, _rgb(BG))
        im = Image.composite(im, dark, mask)
        SPLASH_BG.parent.mkdir(parents=True, exist_ok=True)
        tmp = SPLASH_BG.with_suffix(".part")
        im.save(tmp, "JPEG", quality=88)
        tmp.replace(SPLASH_BG)
    except Exception:
        pass


def _splash_bg_image(size):
    """Pozadina za splash: sačuvana, ili prva Minecraft slika iz keša, ili ništa (crno)."""
    try:
        if not SPLASH_BG.exists():
            imgs = sorted((CACHE / "img").glob("*.jpg"), key=lambda f: f.stat().st_size, reverse=True)
            imgs += sorted((CACHE / "img").glob("*.png"), key=lambda f: f.stat().st_size, reverse=True)
            if imgs:
                make_splash_bg(imgs[0], size)
        if SPLASH_BG.exists():
            im = Image.open(SPLASH_BG).convert("RGB")
            if im.size != size:
                im = ImageOps.fit(im, size, getattr(Image, "Resampling", Image).LANCZOS)
            return im
    except Exception:
        pass
    return None


class IntroScreen(ctk.CTkToplevel):
    """Intro prije loading ekrana: BEZ pozadine, samo FELYX logo i ime "lebde" na desktopu,
    kratko stoje pa se utope u loading. Klik na logo/tekst preskače intro."""

    W, H = 500, 500
    LOGO = 170
    DUR = 2.1          # koliko intro traje (s), bez fade-outa
    FADE_OUT = 0.28
    KEY = "#010102"    # boja koja postaje providna (ne koristi se nigdje drugo)

    def __init__(self, master, then):
        super().__init__(master)
        self._then = then
        self.overrideredirect(True)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self._x, self._y = (sw - self.W) // 2, (sh - self.H) // 2
        self.geometry(f"{self.W}x{self.H}+{self._x}+{self._y}")
        self._set_alpha(0.0)
        try:
            self.attributes("-topmost", True)
        except Exception:
            pass
        # providna pozadina: Windows -transparentcolor, macOS -transparent
        self._bg = self.KEY
        transparent = False
        try:
            self.configure(fg_color=self.KEY)
            self.attributes("-transparentcolor", self.KEY)
            transparent = True
        except Exception:
            try:
                self.attributes("-transparent", True)
                self.configure(fg_color="systemTransparent")
                self._bg = "systemTransparent"
                transparent = True
            except Exception:
                pass
        if not transparent:          # Linux bez kompozitora: ostaje tamna pozadina
            self._bg = BG
            self.configure(fg_color=BG)
        self.cv = tkinter.Canvas(self, width=self.W, height=self.H, bg=self._bg, highlightthickness=0, bd=0)
        self.cv.pack(fill="both", expand=True)

        # logo u nekoliko veličina (zoom 86% -> 100%); ivice se stapaju s tamnom bojom
        # da ne ostane ružan rub oko loga na providnoj pozadini
        self._logo = []
        try:
            from PIL import ImageTk
            lg = logo_image()
            bb = lg.getchannel("A").getbbox()
            if bb:
                lg = lg.crop(bb)
            r, g, b = _rgb(ACCENT)
            for i in range(16):
                t = _ease_out(i / 15)
                k = self.LOGO * (0.86 + 0.14 * t) / max(lg.size)
                size = (max(1, round(lg.width * k)), max(1, round(lg.height * k)))
                a = lg.getchannel("A").resize(size, Image.LANCZOS)
                a = a.point(lambda v: 0 if v < 40 else v)            # odreži skoro providne piksele
                fr = Image.new("RGBA", size, (r, g, b, 255))
                fr.putalpha(a)
                self._logo.append(ImageTk.PhotoImage(fr))
        except Exception:
            self._logo = []

        import tkinter.font as tkfont
        self._f_name = tkfont.Font(family="Segoe UI", size=40, weight="bold")
        self._f_sub = ("Segoe UI", 10, "bold")
        self._letters = "FELYX"
        ws = [self._f_name.measure(c) for c in self._letters]
        gap = 6
        total = sum(ws) + gap * (len(ws) - 1)
        x = self.W / 2 - total / 2
        self._lx = []
        for w_ in ws:
            self._lx.append(x + w_ / 2)
            x += w_ + gap

        self.t0 = time.perf_counter()
        self.alive = True
        self._closing = None
        self.bind("<Button-1>", lambda _e: self.skip())
        self.cv.bind("<Button-1>", lambda _e: self.skip())
        self._tick()
        self.update()
        taskbar_icon(self)

    def _draw(self, t):
        cv = self.cv
        cv.delete("all")
        cx = self.W / 2
        ly = 190
        shade = "#0d0d10"   # tamna sjena ispod teksta da se vidi i na svijetlom desktopu
        # logo: zoom (0.05s - 0.7s); pojavljivanje radi providnost cijelog prozora
        lt = max(0.0, min(1.0, (t - 0.05) / 0.65))
        if self._logo:
            if lt > 0:
                cv.create_image(cx, ly + 8 * (1 - _ease_out(lt)), image=self._logo[int(round(lt * 15))])
        elif lt > 0:
            cv.create_text(cx, ly, text="F", fill=ACCENT, font=("Segoe UI", 64, "bold"))
        # FELYX: slovo po slovo (0.5s - 1.1s), svako klizne gore
        for i, ch in enumerate(self._letters):
            k = max(0.0, min(1.0, (t - 0.5 - i * 0.09) / 0.3))
            if k <= 0:
                continue
            y = 330 + 14 * (1 - _ease_out(k))
            cv.create_text(self._lx[i] + 2, y + 2, text=ch, fill=shade, font=self._f_name)
            cv.create_text(self._lx[i], y, text=ch, fill=TEXT, font=self._f_name)
        # LAUNCHER + zelena linija (1.0s - 1.5s)
        k = _ease_out(max(0.0, min(1.0, (t - 1.0) / 0.4)))
        if k > 0:
            cv.create_text(cx + 1, 379, text="L A U N C H E R", fill=shade, font=self._f_sub)
            cv.create_text(cx, 378, text="L A U N C H E R", fill=TEXT if k > 0.5 else MUTED, font=self._f_sub)
            half = 60 * k
            cv.create_line(cx - half, 400, cx + half, 400, fill=EMERALD, width=3)

    def _tick(self):
        if not self.alive:
            return
        now = time.perf_counter()
        t = now - self.t0
        try:
            if self._closing is None:
                self._set_alpha(_ease_out(min(1.0, t / 0.45)))
                if t >= self.DUR:
                    self._closing = now
            else:
                k = min(1.0, (now - self._closing) / self.FADE_OUT)
                self._set_alpha(1.0 - k)
                if k >= 1.0:
                    self._done()
                    return
            self._draw(min(t, self.DUR))
            self.after(16, self._tick)
        except Exception:
            self._done()

    def skip(self):
        if self._closing is None:
            self._closing = time.perf_counter()

    def _done(self):
        if not self.alive:
            return
        self.alive = False
        try:
            self.destroy()
        except Exception:
            pass
        self._then()

    def _set_alpha(self, a):
        try:
            self.attributes("-alpha", max(0.0, min(1.0, a)))
        except Exception:
            pass


class SplashScreen(ctk.CTkToplevel):
    """Loading ekran (pravougaonik): logo se puni odozdo nagore kako se launcher stvarno učitava,
    a ispod piše koliko je procenata gotovo."""

    W, H = 500, 500
    LOGO = 200         # veličina loga (px)
    LEVELS = 100       # koliko "nivoa" punjenja (1 po procentu)

    def __init__(self, master):
        super().__init__(master)
        self.overrideredirect(True)
        self.configure(fg_color=BORDER)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self._x, self._y = (sw - self.W) // 2, (sh - self.H) // 2
        self.geometry(f"{self.W}x{self.H}+{self._x}+{self._y + 14}")
        self._set_alpha(0.0)          # kreće providno pa se glatko pojavi
        try:
            self.attributes("-topmost", True)
        except Exception:
            pass
        box = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        box.pack(fill="both", expand=True, padx=1, pady=1)

        self.cv = tkinter.Canvas(box, width=self.W - 2, height=self.H - 2, bg=BG, highlightthickness=0, bd=0)
        self.cv.pack(fill="both", expand=True)

        # zamućena Minecraft pozadina (ako postoji)
        self._bg = None
        try:
            from PIL import ImageTk
            bgi = _splash_bg_image((self.W - 2, self.H - 2))
            if bgi is not None:
                self._bg = ImageTk.PhotoImage(bgi)
        except Exception:
            self._bg = None

        # svi nivoi punjenja loga napravljeni jednom (prazan = providno bijel, pun = bijel)
        self._frames = []
        try:
            from PIL import ImageTk
            lg = logo_image()
            bb = lg.getchannel("A").getbbox()      # samo mačka, bez prazne ivice -> punjenje prati pravi oblik
            if bb:
                lg = lg.crop(bb)
            k = self.LOGO / max(lg.size)
            lg = lg.resize((max(1, round(lg.width * k)), max(1, round(lg.height * k))), Image.LANCZOS)
            alpha = lg.getchannel("A")
            r, g, b = _rgb(ACCENT)
            full = Image.new("RGBA", lg.size, (r, g, b, 255))
            full.putalpha(alpha)
            if self._bg is not None:
                empty = Image.new("RGBA", lg.size, (255, 255, 255, 255))
                empty.putalpha(alpha.point(lambda v: int(v * 0.2)))
            else:
                dr, dg, db = _rgb(BORDER)
                empty = Image.new("RGBA", lg.size, (dr, dg, db, 255))
                empty.putalpha(alpha)
            lw, n = lg.size
            for i in range(self.LEVELS + 1):
                fr = empty.copy()
                top = n - round(n * i / self.LEVELS)
                if top < n:
                    part = full.crop((0, top, lw, n))
                    fr.paste(part, (0, top), part)
                self._frames.append(ImageTk.PhotoImage(fr))
        except Exception:
            self._frames = []

        self.target = 0.0      # pravi napredak
        self.shown = 0.0       # ono što se crta (glatko sustiže pravi napredak)
        self.text = ""
        self.t0 = time.perf_counter()
        self.alive = True
        self._appearing = True
        self._draw()
        self._tick()
        self.update()
        taskbar_icon(self)

    def _draw(self):
        cv = self.cv
        cv.delete("all")
        cx = (self.W - 2) / 2
        ly = 200                                   # sredina loga
        p = max(0.0, min(1.0, self.shown))

        if self._bg is not None:
            cv.create_image(0, 0, image=self._bg, anchor="nw")
        # blagi sjaj iza loga, jači kako se puni (samo na crnoj pozadini)
        for i in (range(5, 0, -1) if self._bg is None else ()):
            rad = self.LOGO * 0.42 + i * 10
            col = _mix(BG, ACCENT, (0.015 + 0.05 * p) * (6 - i) / 5)
            cv.create_oval(cx - rad, ly - rad, cx + rad, ly + rad, fill=col, outline="")

        if self._frames:
            cv.create_image(cx, ly, image=self._frames[int(round(p * self.LEVELS))])
        else:
            cv.create_text(cx, ly, text="F", fill=_mix(PANEL_2, ACCENT, p), font=("Segoe UI", 56, "bold"))

        cv.create_text(cx, 345, text=f"{int(p * 100)}%", fill=TEXT, font=("Segoe UI", 28, "bold"))
        cv.create_text(cx, 385, text=self.text, fill=MUTED if self._bg is None else "#b4b4bc", font=("Segoe UI", 11))
        cv.create_text(16, self.H - 16, text="FELYX LAUNCHER", fill=BORDER if self._bg is None else MUTED,
                       font=("Segoe UI", 9, "bold"), anchor="w")
        cv.create_text(self.W - 18, self.H - 16, text=f"v{APP_VERSION}", fill=BORDER if self._bg is None else MUTED,
                       font=("Segoe UI", 9), anchor="e")

    def _tick(self):
        if not self.alive:
            return
        d = self.target - self.shown
        self.shown = self.target if abs(d) < 0.002 else self.shown + d * 0.2
        if self._appearing:                        # glatko pojavljivanje: fade-in + lagano klizi gore
            k = _ease_out(min(1.0, (time.perf_counter() - self.t0) / 0.45))
            self._set_alpha(k)
            try:
                self.geometry(f"+{self._x}+{self._y + int(14 * (1 - k))}")
            except Exception:
                pass
            if k >= 1.0:
                self._appearing = False
        try:
            self._draw()
            self.after(16, self._tick)
        except Exception:
            self.alive = False

    def step(self, frac, text):
        try:
            self.target = max(self.target, min(1.0, frac))
            self.text = text
            self.update()      # odmah nacrtaj, da logo prati pravo učitavanje
        except Exception:
            pass

    def finish(self, then):
        """Dopuni logo do kraja pa tek onda zatvori (da ne skoči sa 80% na kraj)."""
        self.target = 1.0
        def wait():
            if not self.alive or self.shown >= 0.999:
                then()
            else:
                self.after(16, wait)
        wait()

    def _set_alpha(self, a):
        try:
            self.attributes("-alpha", max(0.0, min(1.0, a)))
        except Exception:
            pass

    def close(self):
        self.alive = False
        try:
            self.destroy()
        except Exception:
            pass


class Launcher(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self._t0 = time.perf_counter()
        self.withdraw()                       # glavni prozor čeka dok se sve ne učita
        self.intro = IntroScreen(self, then=self._start_loading)   # prvo logo i ime, pa loading

    def _start_loading(self):
        self.intro = None
        self._t0 = time.perf_counter()        # vrijeme učitavanja se mjeri bez intra
        self.splash = SplashScreen(self)
        self.splash.step(0.03, "Pokrećem…")
        self.after(10, self._boot)

    def _boot(self):
        """Pravo učitavanje, korak po korak. Traka ide brzinom diska: SSD proleti, HDD traje duže."""
        steps = [
            ("Čitam podešavanja…", self._boot_config),
            ("Pripremam prozor…", self._boot_window),
            ("Učitavam meni…", self._build_sidebar),
            ("Učitavam početnu…", lambda: self._boot_page("home", HomePage)),
            ("Učitavam verzije…", lambda: self._boot_page("versions", VersionsPage)),
            ("Učitavam modove…", lambda: self._boot_page("mods", ModsPage)),
            ("Učitavam modpackove…", lambda: self._boot_page("modpacks", ModpacksPage)),
            ("Učitavam skinove…", lambda: self._boot_page("skin", SkinPage)),
            ("Učitavam podešavanja…", lambda: self._boot_page("settings", SettingsPage)),
            ("Učitavam vesti i verzije…", self._boot_media),
        ]
        n = len(steps)
        # Koliko je koji korak trajao prošli put NA OVOM računaru (HDD / SSD / NVMe).
        # Traka se puni srazmerno stvarnom vremenu, pa ne skače i ne "stoji" na sporom koraku.
        prof = {}
        try:
            prof = json.loads(CONFIG_FILE.read_text(encoding="utf-8")).get("boot_profile", {}) or {}
        except Exception:
            prof = {}
        keys = [lbl for lbl, _ in steps] + ["media"]
        w = [max(0.005, float(prof.get(k, 0.05))) for k in keys]
        # šta mora da se skine sa interneta? (brza provera keša, bez interneta)
        self._est = self._boot_estimate_downloads()
        self._net_item = max(0.15, float(prof.get("net_item", 0.6)))   # koliko traje jedan fajl na OVOJ mreži
        w[-1] += self._est["items"] * self._net_item
        tot = sum(w)
        self._boot_marks = []
        acc = 0.0
        for x in w:
            self._boot_marks.append(acc / tot)
            acc += x
        self._boot_marks.append(1.0)
        self._boot_times = {}
        # 3%..97% je pravo učitavanje, ostatak je "Spremno"
        span = lambda f: 0.03 + 0.94 * f

        def run(i):
            if i >= n:
                self._boot_wait_media()
                return
            label, fn = steps[i]
            self.splash.step(span(self._boot_marks[i]), label)
            t = time.perf_counter()
            try:
                fn()
            except Exception:
                self.splash.close()
                _fatal("Launcher je pukao pri učitavanju:\n\n" + traceback.format_exc())
                return
            self._boot_times[label] = time.perf_counter() - t
            self.splash.step(span(self._boot_marks[i + 1]), label)
            self.after(1, run, i + 1)

        self._boot_span = span
        run(0)

    def _boot_config(self):
        self.cfg = load_config()
        threading.Thread(target=link_all_saves, args=(self.cfg,), daemon=True).start()
        self.busy = False
        self._max = 1
        self.media = Media()
        self.current = "home"
        self._img_cache = {}
        self._pil_cache = {}
        self.pages = {}

    def _boot_window(self):
        self.title(APP_NAME)
        style_window(self)
        self.geometry("1180x720")
        self.minsize(980, 620)
        self.configure(fg_color=BG)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.content = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)
        self._build_toast()

    def _boot_page(self, key, cls):
        page = cls(self.content, self)
        page.grid(row=0, column=0, sticky="nsew")
        self.pages[key] = page

    def _boot_estimate_downloads(self):
        """Koliko fajlova treba skinuti pri ovom startu (lista verzija, vesti, slike, loaderi)."""
        jsons = sum(not cache_fresh(n, a) for n, a in (("versions.json", 3600), ("patchnotes.json", 6 * 3600),
                                                      ("news.json", 3 * 3600)))
        imgs = 0
        try:
            nw = json.loads((CACHE / "news.json").read_text(encoding="utf-8"))
            for n in [n for n in nw.get("entries", []) if n.get("category") == "Minecraft: Java Edition"][:5]:
                u = (n.get("playPageImage") or n.get("newsPageImage") or {}).get("url")
                if u and not image_cache_path(u)[1].exists():
                    imgs += 1
        except Exception:
            imgs = 6                      # prvi start: sve slike se skidaju
        loaders = 0 if cache_fresh(LOADER_CACHE, LOADER_CACHE_AGE) else len(MOD_LOADERS) + 1
        return {"jsons": jsons, "imgs": imgs, "loaders": loaders, "items": jsons + imgs + loaders}

    def _boot_media(self):
        NET.reset()
        self._media_done = threading.Event()
        self._media_prog = (0.0, "Učitavam vesti i verzije…")

        def prog(frac, text):
            self._media_prog = (max(self._media_prog[0], frac), text)

        def work():
            try:
                self._load_media(prog)
            finally:
                self._media_done.set()
        threading.Thread(target=work, daemon=True).start()
        self._media_wait_start = time.perf_counter()

    def _preload_images(self, prog=lambda f, t: None):
        """Pročita slike za početnu (vesti + velika slika) sa diska i dekodira ih unapred,
        da se početna pojavi kompletna. Na HDD-u ovo traje duže, na NVMe proleti."""
        urls = []
        try:
            for n in self.media.news[:5]:
                u = (n.get("playPageImage") or n.get("newsPageImage") or {}).get("url")
                if u:
                    urls.append(u)
        except Exception:
            pass
        try:
            inst = self.pages["home"].selected()
            ver = inst["version"] if inst else ""
            hu = None
            if inst and not inst.get("modpack") and not era_art(ver):
                hu = article_hero(ver)            # 26.x: HD slika iz članka, odmah oštra
            hu = hu or self.media.version_image(ver, wide=True)
            if hu:
                urls.insert(0, hu)
        except Exception:
            pass
        total = len(urls)
        for i, u in enumerate(urls):
            prog(i / max(1, total), f"Učitavam slike {i + 1}/{total}…")
            try:
                path = fetch_image(u)
                if str(path) not in self._pil_cache:
                    im = Image.open(path)
                    im.load()                      # stvarno čitanje sa diska
                    self._pil_cache[str(path)] = im.convert("RGBA")
            except Exception:
                pass
        prog(1.0, "Slike spremne")

    def _boot_wait_media(self):
        """Čeka vesti, verzije i slike (sa diska, ili interneta prvi put). Traka prati pravi napredak.
        Ako internet zaglavi, posle 10 s ide dalje, a ostatak se dočita u pozadini."""
        now = time.perf_counter()
        waited = now - self._media_wait_start
        a, b = self._boot_marks[-2], self._boot_marks[-1]
        frac, text = self._media_prog
        with NET.lock:
            active, cur, cur_total, done = NET.active, NET.cur, NET.cur_total, NET.done
            idle = now - NET.last
            speed = NET.speed()
        if not hasattr(self, "_media_last_frac") or frac != self._media_last_frac:
            self._media_last_frac, self._media_last_move = frac, now
        stuck = min(idle, now - self._media_last_move) > 15      # 15 s ništa ne stiže = internet zaglavio
        if not self._media_done.is_set() and not stuck and waited < 180:
            if done:                                              # nešto se stvarno skida: pokaži koliko
                mb = lambda x: f"{x / 1048576:.1f} MB" if x >= 1048576 else f"{max(1, x // 1024)} KB"
                part = f"{mb(cur)} / {mb(cur_total)}" if active and cur_total else mb(done)
                sp = f" · {mb(speed)}/s" if speed > 0 else ""
                text = f"{text.rstrip('…')}  ·  {part}{sp}"
                if active and cur_total:                          # i traka napreduje unutar fajla
                    frac = min(1.0, frac + 0.04 * cur / cur_total)
            elif idle > 5 and active:
                text = "Čekam internet…"
            self.splash.step(self._boot_span(a + (b - a) * frac), text)
            self.after(16, self._boot_wait_media)
            return
        if not self._media_done.is_set():
            self.splash.step(self._boot_span(b), "Internet je spor, ostatak se učitava u pozadini…")
        with NET.lock:
            net_files, net_secs = NET.files, NET.seconds
        # vreme sa diska i vreme interneta se pamte odvojeno, da sledeći start traka bude tačna
        if net_files:
            self._boot_times["net_item"] = max(0.15, net_secs / net_files)
            self._boot_times["media"] = max(0.01, waited - net_secs)
        else:
            self._boot_times["media"] = waited
        try:
            old = self.cfg.get("boot_profile", {}) or {}
            # blago usrednjavanje, da jedan čudan start ne pokvari traku
            prof = dict(old)        # zadrži i ono što ovaj put nije mjereno (npr. brzinu interneta)
            prof.update({k: round(0.5 * v + 0.5 * old.get(k, v), 4) for k, v in self._boot_times.items()})
            self.cfg["boot_profile"] = prof
        except Exception:
            pass
        self.splash.step(1.0, "Spremno ✓")
        self.splash.finish(lambda: self.after(150, self._boot_done))

    def _boot_done(self):
        self.show("home")
        # glatki prelaz: loading ekran nestaje dok se launcher pojavljuje (crossfade)
        try:
            self.attributes("-alpha", 0.0)
        except Exception:
            pass
        # launcher se pojavi na sredini ekrana, malo niže, pa klizne na mesto
        self.update_idletasks()
        w, h = 1180, 720
        self._win_x = max(0, (self.winfo_screenwidth() - w) // 2)
        self._win_y = max(0, (self.winfo_screenheight() - h) // 2 - 20)
        self.geometry(f"{w}x{h}+{self._win_x}+{self._win_y + 28}")
        # meni i stranica kreću sakriveni, pa ulaze animirano
        for b in self.nav.values():
            b.configure(text_color=PANEL)
        try:
            pg = self.pages[self.current]
            pg.grid_forget()
            pg.place(x=60, y=0, relwidth=1, relheight=1)
        except Exception:
            pass
        self.deiconify()
        self.update_idletasks()
        self.splash.lift()
        self._fade_t0 = time.perf_counter()
        self._fade_in_main()

    def _fade_in_main(self):
        raw = min(1.0, (time.perf_counter() - self._fade_t0) / 0.6)
        k = _ease_in_out(raw)
        try:
            self.attributes("-alpha", k)
            self.geometry(f"+{self._win_x}+{self._win_y + int(28 * (1 - _ease_out(raw)))}")
        except Exception:
            k = 1.0
        if getattr(self, "splash", None) and self.splash.alive:
            self.splash._set_alpha(1 - k)
            try:
                y = self.splash._y - int(10 * k)
                self.splash.geometry(f"+{self.splash._x}+{y}")
            except Exception:
                pass
        if k < 1.0:
            self.after(12, self._fade_in_main)
            return
        self.splash.close()
        try:
            self.attributes("-alpha", 1.0)
        except Exception:
            pass
        self.lift()
        self.focus_force()
        try:
            home = self.pages["home"]
            home._counts.clear()          # brojevi na početnoj se "odbroje" kad se launcher pojavi
            home._update_stats()
        except Exception:
            pass
        self._intro_t0 = time.perf_counter()
        self._intro_anim()
        self._boot_finished()

    def _intro_anim(self):
        """Posle loading ekrana: stranica glatko uklizne zdesna, a dugmad u meniju se pale jedno po jedno."""
        t = time.perf_counter() - self._intro_t0
        k = _ease_out(min(1.0, t / 0.5))
        pg = self.pages.get(self.current)
        try:
            if k < 1.0:
                pg.place_configure(x=int(60 * (1 - k)))
            elif pg.winfo_manager() == "place":
                pg.place_forget()
                pg.grid(row=0, column=0, sticky="nsew")
        except Exception:
            pass
        done = k >= 1.0
        for i, (key, b) in enumerate(self.nav.items()):
            bk = min(1.0, max(0.0, (t - 0.06 * i) / 0.3))
            target = NAV_SEL_TEXT if key == self.current else MUTED
            try:
                b.configure(text_color=_mix(PANEL, target, _ease_out(bk)))
            except Exception:
                pass
            done = done and bk >= 1.0
        if not done:
            self.after(14, self._intro_anim)
        else:
            for key, b in self.nav.items():
                b.configure(text_color=NAV_SEL_TEXT if key == self.current else MUTED)
            self._ready = True

    def _boot_finished(self):
        secs = time.perf_counter() - self._t0
        self.cfg["last_boot_s"] = round(secs, 2)
        self.save()
        self.set_status(f"FELYX učitan za {secs:.1f} s")
        self._game_hidden = False
        self.rpc = DiscordRPC()
        self.rpc.idle(self.player_name())
        self.rpc.configure(self.cfg.get("discord_rpc", True))
        self.protocol("WM_DELETE_WINDOW", self._quit)
        # lista verzija se napravi u pozadini, pa je klik na Verzije odmah spreman
        self.after(900, lambda: self.pages["versions"].refresh())
        self.after(2500, lambda: self.check_for_update(silent=True))

    def check_for_update(self, silent=False, on_result=None):
        """Provjeri novu verziju u pozadini. silent=True: ništa ne javlja ako nema update-a ili interneta."""
        def work():
            try:
                info = check_update(self.cfg)
                err = None
            except Exception as e:
                info, err = None, e
            def show():
                if on_result:
                    on_result(info, err)
                if info and not (silent and self.cfg.get("skip_update") == info["version"]):
                    UpdateDialog(self, info)
            self.ui(show)
        threading.Thread(target=work, daemon=True).start()

    def _quit(self):
        try:
            self.rpc.shutdown()
        except Exception:
            pass
        self.destroy()

    def apply_discord(self):
        self.rpc.configure(self.cfg.get("discord_rpc", True))

    def _load_media(self, prog=lambda f, t: None):
        est = getattr(self, "_est", None) or {"jsons": 3, "imgs": 6, "loaders": 0}
        # svaki deo dobije deo trake srazmerno tome koliko posla ima (keš = malo, skidanje = puno)
        a = 0.2 + est["jsons"]
        b = 0.3 + est["imgs"]
        c = 0.1 + est["loaders"]
        tot = a + b + c
        a, b = a / tot, (a + b) / tot
        self.media.load(lambda f, t: prog(a * f, t))
        self._preload_images(lambda f, t: prog(a + (b - a) * f, t))
        self.ui(self._media_ready)
        load_loader_support(lambda f, t: prog(b + (1 - b) * f, t))
        self.ui(self._loaders_ready)

    def _loaders_ready(self):
        if self.current in ("home", "versions", "mods"):
            self.pages[self.current].refresh()

    def _media_ready(self):
        for key in ("home", "versions", "mods", "modpacks"):
            self.pages[key].media_ready()

    # ----- slike -----
    def make_image(self, path, w, h, darken=1.0, cache=True, contain=False, glass=False, rounded=0, bg=None,
                   pil=None):
        """contain=True: cela slika u sredini, sa zamućenom pozadinom (za kvadratne slike).
        pil = već obrađena slika (iz pozadinske niti) -> ovdje se samo napravi CTkImage."""
        key = (str(path), w, h, darken, contain, glass, rounded, bg)
        if cache and key in self._img_cache:
            return self._img_cache[key]
        if pil is not None:
            img = ctk.CTkImage(light_image=pil, dark_image=pil, size=(w, h))
            if cache:
                self._img_cache[key] = img
            return img
        im = self._make_pil(path, w, h, darken, contain, glass, rounded, bg)
        img = ctk.CTkImage(light_image=im, dark_image=im, size=(w, h))
        if cache:
            self._img_cache[key] = img
        return img

    def _make_pil(self, path, w, h, darken=1.0, contain=False, glass=False, rounded=0, bg=None):
        """Sva teška obrada slike (bez Tk), sigurno za pozadinsku nit."""
        src = self._pil_cache.get(str(path))
        if src is None:
            src = Image.open(path).convert("RGBA")   # providnost ikonica se čuva
            self._pil_cache[str(path)] = src
        size = (max(w, 1) * 2, max(h, 1) * 2)
        lanczos = getattr(Image, "Resampling", Image).LANCZOS
        if rounded and not glass and darken == 1.0 and not contain:
            # ikonice: zaobljeni uglovi kao prava providnost -> slika se lijepo uklopi u karticu, bez okvira
            im = ImageOps.fit(src, size, lanczos)
            from PIL import ImageDraw, ImageChops
            mask = Image.new("L", size, 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=rounded * 2, fill=255)
            im.putalpha(ImageChops.multiply(im.getchannel("A"), mask))
            return im
        src = src.convert("RGB") if src.mode != "RGB" else src
        im = ImageOps.fit(src, size, lanczos)
        if contain and abs(src.width / src.height - size[0] / size[1]) > 0.2:
            im = im.filter(ImageFilter.GaussianBlur(size[1] // 20 + 2))
            im = ImageEnhance.Brightness(im).enhance(0.5)
            fg = ImageOps.contain(src, size, lanczos)
            im.paste(fg, ((size[0] - fg.width) // 2, (size[1] - fg.height) // 2))
        if darken != 1.0:
            im = ImageEnhance.Brightness(im).enhance(darken)
        if glass:
            im = glass_grade(im, radius=40)
        elif rounded:
            im = round_corners(im, rounded * 2, bg)
        return im

    def with_image(self, url, w, h, on_ready, darken=1.0, contain=False, rounded=0, bg=None):
        """Skine sliku u pozadini pa je postavi kad stigne."""
        if not url:
            return

        def done(path, pil):
            try:
                on_ready(self.make_image(path, w, h, darken, contain=contain, rounded=rounded, bg=bg, pil=pil))
            except Exception:
                pass  # widget je u međuvremenu uklonjen

        def worker():
            try:
                path = fetch_image(url)
            except Exception:
                return
            key = (str(path), w, h, darken, contain, False, rounded, bg)
            pil = None
            if key not in self._img_cache:
                try:
                    pil = self._make_pil(path, w, h, darken, contain, False, rounded, bg)
                except Exception:
                    return
            self.ui(done, path, pil)

        threading.Thread(target=worker, daemon=True).start()

    # ----- UI delovi -----
    def _build_sidebar(self):
        wrap = ctk.CTkFrame(self, fg_color=BG, corner_radius=0, width=236)
        wrap.grid(row=0, column=0, sticky="ns")
        wrap.grid_propagate(False)
        wrap.pack_propagate(False)
        sb = ctk.CTkFrame(wrap, fg_color=PANEL, corner_radius=22, border_width=1, border_color=BORDER)
        sb.pack(fill="both", expand=True, padx=(16, 4), pady=16)

        head = ctk.CTkFrame(sb, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(20, 26))
        try:
            lg = logo_image()
            self._sb_logo = ctk.CTkImage(light_image=lg, dark_image=lg, size=(38, 38))
            ctk.CTkLabel(head, text="", image=self._sb_logo).pack(side="left")
        except Exception:
            ctk.CTkLabel(head, text="N", font=font(24, True), text_color=ACCENT).pack(side="left")
        names = ctk.CTkFrame(head, fg_color="transparent")
        names.pack(side="left", padx=10)
        ctk.CTkLabel(names, text="FELYX", font=font(19, True), text_color=TEXT, height=22).pack(anchor="w")
        ctk.CTkLabel(names, text="LAUNCHER", font=font(10, True), text_color=ACCENT_LIGHT, height=14).pack(anchor="w")

        self.nav = {}
        self._nav_icons = {}
        for key, label in [("home", "Početna"), ("versions", "Verzije"), ("mods", "Modovi"),
                           ("modpacks", "Modpackovi"), ("skin", "Skin"),
                           ("settings", "Podešavanja")]:
            try:
                off, on = nav_icon(key, MUTED), nav_icon(key, EMERALD)
                self._nav_icons[key] = (ctk.CTkImage(light_image=off, dark_image=off, size=(20, 20)),
                                        ctk.CTkImage(light_image=on, dark_image=on, size=(20, 20)))
                ic = self._nav_icons[key][0]
            except Exception:
                ic = None
            b = ctk.CTkButton(sb, text="  " + label, image=ic, compound="left", anchor="w", height=46,
                              corner_radius=14, border_spacing=14,
                              fg_color="transparent", hover_color=PANEL_2, text_color=MUTED,
                              font=font(14, True), command=lambda k=key: self.show(k))
            b.pack(fill="x", padx=12, pady=3)
            self.nav[key] = b

        # kartica profila: popunjava prazan prostor ispod menija.
        # Lik (skin) u punoj veličini, ime, vrsta naloga, koliko je igrano i prečica na Skin.
        acc = ctk.CTkFrame(sb, fg_color=PANEL_2, corner_radius=18, border_width=1, border_color=BORDER)
        acc.pack(side="bottom", fill="x", padx=14, pady=(8, 16))
        # 3D lik: polako se okreće i blago diše; prevuci mišem da ga okreneš
        self._pf_w, self._pf_h = 170, 160
        self.avatar = tkinter.Canvas(acc, width=self._pf_w, height=self._pf_h, bg=PANEL_2,
                                     highlightthickness=0, bd=0, cursor="hand2")
        self.avatar.pack(pady=(12, 4))
        self._pf_img_id = self.avatar.create_image(0, 0, anchor="nw")
        self._pf_photo = None
        self._pf_bg = None
        self._pf_model = None
        self._pf_yaw = 0.5
        self._pf_drag = None
        self._pf_pause = 0.0
        self._pf_t0 = self._pf_last = time.perf_counter()
        self.avatar.bind("<ButtonPress-1>", self._pf_drag_start)
        self.avatar.bind("<B1-Motion>", self._pf_drag_move)
        self.avatar.bind("<ButtonRelease-1>", self._pf_drag_end)
        self.after(200, self._pf_anim)
        self.avatar_name = ctk.CTkLabel(acc, text="", font=font(15, True), text_color=TEXT, height=20)
        self.avatar_name.pack()
        self.avatar_mode = ctk.CTkLabel(acc, text="", font=font(10), text_color=MUTED, height=15)
        self.avatar_mode.pack(pady=(0, 10))
        for wdg in (self.avatar_name, self.avatar_mode):
            wdg.configure(cursor="hand2")
            wdg.bind("<Button-1>", self.account_menu)
        # mini statistika: ukupno igrano | danas
        self._pf_stats = ctk.CTkFrame(acc, fg_color=PANEL, corner_radius=12, height=48)
        self._pf_stats.pack(fill="x", padx=12, pady=(0, 10))
        self._pf_stats.pack_propagate(False)
        self._pf_vals = {}
        for i, (k, lbl) in enumerate((("total", "UKUPNO"), ("today", "DANAS"))):
            col = ctk.CTkFrame(self._pf_stats, fg_color="transparent")
            col.place(relx=0.25 + 0.5 * i, rely=0.5, anchor="center")
            v = ctk.CTkLabel(col, text="0m", font=font(13, True), text_color=TEXT, height=17)
            v.pack()
            ctk.CTkLabel(col, text=lbl, font=font(8, True), text_color=MUTED, height=11).pack()
            self._pf_vals[k] = v
        ctk.CTkFrame(self._pf_stats, fg_color=BORDER, width=1, height=26).place(relx=0.5, rely=0.5, anchor="center")
        self._pf_btn = ctk.CTkButton(acc, text="Promijeni skin", height=32, corner_radius=10,
                                     fg_color="transparent", hover_color=PANEL, border_width=1,
                                     border_color=BORDER, text_color=TEXT, font=font(12, True),
                                     command=lambda: self.show("skin"))
        self._pf_btn.pack(fill="x", padx=12, pady=(0, 12))
        self._pf_full = True
        # nizak prozor: kartica postane kompaktna (bez lika i statistike) da ne pokrije meni
        sb.bind("<Configure>", lambda e: self._profile_fit(e.height), add="+")
        self._acc_card = acc
        self.refresh_avatar()

        # mini progress u sidebaru: vidi se sa bilo koje stranice dok nešto skida/pokreće
        self.sb_prog = ctk.CTkFrame(sb, fg_color=PANEL, corner_radius=14, border_width=1, border_color=PANEL)
        top = ctk.CTkFrame(self.sb_prog, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=(9, 4))
        self.sb_prog_text = ctk.CTkLabel(top, text="", font=font(11, True), text_color=PANEL, height=15, anchor="w")
        self.sb_prog_text.pack(side="left", fill="x", expand=True)
        self.sb_prog_pct = ctk.CTkLabel(top, text="", font=font(11, True), text_color=PANEL, height=15)
        self.sb_prog_pct.pack(side="right")
        self.sb_prog_bar = SmoothProgressBar(self.sb_prog, height=4, corner_radius=2,
                                             progress_color=PANEL, fg_color=PANEL)
        self.sb_prog_bar.set(0)
        self.sb_prog_bar.pack(fill="x", padx=12, pady=(0, 10))
        self._sbp = {"k": 0.0, "shown": False, "done_at": None, "job": None}
        self.after(300, self._sb_prog_tick)

    def _sb_prog_paint(self, k):
        e = _ease_in_out(k)
        try:
            self.sb_prog.configure(fg_color=_mix(PANEL, PANEL_2, e), border_color=_mix(PANEL, BORDER, e))
            self.sb_prog_text.configure(text_color=_mix(PANEL_2, TEXT, e))
            self.sb_prog_pct.configure(text_color=_mix(PANEL_2, ACCENT_LIGHT, e))
            self.sb_prog_bar.configure(progress_color=_mix(PANEL_2, ACCENT, e), fg_color=_mix(PANEL_2, BORDER, e))
        except Exception:
            pass

    def _sb_prog_fade(self, show):
        st = self._sbp
        if st["job"] is not None:
            try:
                self.after_cancel(st["job"])
            except Exception:
                pass
            st["job"] = None
        if show and not self.sb_prog.winfo_ismapped():
            self.sb_prog.pack(side="bottom", fill="x", padx=14, pady=(0, 2), before=self._acc_card)

        def tick():
            st["job"] = None
            st["k"] = max(0.0, min(1.0, st["k"] + (0.016 / 0.22) * (1 if show else -1)))
            self._sb_prog_paint(st["k"])
            if (show and st["k"] < 1) or (not show and st["k"] > 0):
                st["job"] = self.after(16, tick)
            elif not show:
                self.sb_prog.pack_forget()
        tick()

    def _sb_prog_tick(self):
        """Prati da li launcher nešto radi i drži mini traku u sidebaru u toku."""
        st = self._sbp
        try:
            if self.busy:
                frac = float(getattr(self, "_prog_frac", 0) or 0)
                txt = (getattr(self, "_last_status", "") or "Radim…").rstrip("…. ")
                self.sb_prog_text.configure(text=(txt[:20] + "…") if len(txt) > 20 else txt)
                self.sb_prog_pct.configure(text=f"{int(frac * 100)}%")
                self.sb_prog_bar.set(frac)
                st["done_at"] = None
                if not st["shown"]:
                    st["shown"] = True
                    self._sb_prog_fade(True)
            elif st["shown"]:
                if st["done_at"] is None:
                    st["done_at"] = time.time()
                    self.sb_prog_bar.set(1)
                    self.sb_prog_pct.configure(text="✓")
                elif time.time() - st["done_at"] > 1.2:
                    st["shown"] = False
                    self._sb_prog_fade(False)
        except Exception:
            pass
        self.after(200, self._sb_prog_tick)

    def _avatar_glow(self):
        """Posle Microsoft prijave avatar kartica par puta zasvetli."""
        card_ = getattr(self, "_acc_card", None)
        if card_ is None:
            return
        t0 = time.perf_counter()

        def tick():
            t = time.perf_counter() - t0
            if t >= 1.8:
                try:
                    card_.configure(border_color=BORDER, fg_color=PANEL_2)
                except Exception:
                    pass
                return
            k = (math.sin(t / 1.8 * 3 * 2 * math.pi - math.pi / 2) + 1) / 2 * (1 - t / 1.8 * 0.5)
            try:
                card_.configure(border_color=_mix(BORDER, EMERALD, k))
            except Exception:
                return
            self.after(16, tick)
        tick()

    def _build_toast(self):
        """Mala obavještenja dole desno (umjesto statusne trake); sama nestanu."""
        self.toast = ctk.CTkFrame(self.content, fg_color=PANEL_2, corner_radius=16, border_width=1, border_color=BORDER)
        self.status_text = ctk.CTkLabel(self.toast, text="", font=font(12, True), text_color=TEXT, anchor="w")
        self.status_text.pack(fill="x", padx=16, pady=(10, 4))
        self.progress = SmoothProgressBar(self.toast, width=280, height=6, corner_radius=3,
                                           progress_color=ACCENT, fg_color=BORDER)
        self.progress.set(0)
        self.progress.pack(padx=16, pady=(0, 12))
        self._toast_job = None

    def _hide_toast(self):
        self._toast_job = None
        if self.busy:
            self._toast_job = self.after(1500, self._hide_toast)
            return
        self._toast_slide(360, self.toast.place_forget)

    def player_name(self):
        acc = self.cfg.get("account")
        return acc["name"] if acc else (self.cfg["username"] or "Steve")

    def refresh_avatar(self):
        name = self.player_name()
        acc = self.cfg.get("account")
        new_id = acc["id"] if acc else None
        glow = new_id is not None and hasattr(self, "_avatar_last_id") and self._avatar_last_id != new_id
        self._avatar_last_id = new_id
        if glow:
            self._avatar_glow()
        # stara slika ostaje živa dok se ne postavi nova (CTk inače pukne s "image doesn't exist")
        self.avatar_name.configure(text=name if len(name) <= 16 else name[:15] + "…")
        self.avatar_mode.configure(text=("● Microsoft nalog" if acc else "Offline") + "  ▾",
                                   text_color="#4ade80" if acc else MUTED)
        uid = acc["id"] if acc else None
        sid = None if acc else self.cfg.get("offline_skin")
        cid = None if acc else self.cfg.get("offline_cape")
        cosm = () if acc else tuple(active_cosmetics(self.cfg))
        slim_cfg = None
        if sid:
            try:
                slim_cfg = next((x.get("model") == "slim" for x in skins_load() if x.get("id") == sid), None)
            except Exception:
                slim_cfg = None

        def load():
            im = None
            try:
                if acc and PREM_STATE.get("id") == uid and skin_path(PREM_SKIN_ID).exists():
                    im = Image.open(skin_path(PREM_SKIN_ID)).convert("RGBA")
                elif acc:
                    im = Image.open(fetch_image(f"https://mc-heads.net/skin/{uid}")).convert("RGBA")
                elif sid and skin_path(sid).exists():
                    im = Image.open(skin_path(sid)).convert("RGBA")
            except Exception:
                im = None
            if im is None:
                try:
                    im = default_skin().convert("RGBA")
                except Exception:
                    im = None
            model = None
            if im is not None:
                try:
                    if cosm:
                        im = apply_cosmetics(im, cosm)
                except Exception:
                    pass
                cape = None
                if cid:
                    try:
                        cape = Image.open(cape_path(cid)).convert("RGBA")
                    except Exception:
                        cape = None
                try:
                    slim = slim_cfg if slim_cfg is not None else skin_guess_slim(im)
                    model = SkinModel3D(im, slim, cape)
                except Exception:
                    model = None

            def put():
                cur = self.cfg.get("account")
                if (cur["id"] if cur else None) != uid:
                    return
                self._pf_model = model
                self._pf_render()
            self.ui(put)
        threading.Thread(target=load, daemon=True).start()
        self._refresh_profile_stats()

    # ----- 3D lik u kartici profila -----
    def _pf_geom(self):
        W, H = self._pf_w, self._pf_h
        sc = H * 0.66 / 32
        return W, H, sc, W / 2, H * 0.47

    def _pf_make_bg(self):
        from PIL import ImageDraw
        W, H, sc, cx, cy = self._pf_geom()
        bg = Image.new("RGBA", (W, H), _rgb(PANEL_2) + (255,))
        # blagi sjaj iza lika i sjena ispod nogu
        glow = Image.new("L", (W, H), 0)
        ImageDraw.Draw(glow).ellipse((cx - 9 * sc, cy - 13 * sc, cx + 9 * sc, cy + 13 * sc), fill=60)
        glow = glow.filter(ImageFilter.GaussianBlur(int(sc * 4)))
        bg = Image.composite(Image.new("RGBA", (W, H), _rgb(_mix(PANEL_2, EMERALD, 0.35)) + (255,)), bg, glow)
        fy = cy + 16 * sc * math.cos(SkinModel3D.PITCH) + sc * 0.6
        sh = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sh).ellipse((cx - 6 * sc, fy - 1.6 * sc, cx + 6 * sc, fy + 1.6 * sc), fill=140)
        sh = sh.filter(ImageFilter.GaussianBlur(max(2, int(sc * 1.1))))
        return Image.composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)), bg, sh)

    def _pf_render(self):
        from PIL import ImageTk
        W, H, sc, cx, cy = self._pf_geom()
        if self._pf_bg is None:
            self._pf_bg = self._pf_make_bg()
        frame = self._pf_bg.copy()
        if self._pf_model is not None:
            try:
                # walk=False: lik stoji, samo glava blago gleda okolo
                self._pf_model.render(frame, self._pf_yaw, time.perf_counter() - self._pf_t0, sc, cx, cy, walk=False)
            except Exception:
                pass
        frame = frame.convert("RGB")
        if self._pf_photo is None:
            self._pf_photo = ImageTk.PhotoImage(frame)
            self.avatar.itemconfigure(self._pf_img_id, image=self._pf_photo)
        else:
            self._pf_photo.paste(frame)

    def _pf_anim(self):
        delay = 300
        try:
            visible = (self.avatar.winfo_ismapped() and self.state() != "iconic"
                       and self._pf_model is not None)
            now = time.perf_counter()
            if visible:
                dt = min(0.1, now - self._pf_last)
                if self._pf_drag is None and now > self._pf_pause:
                    self._pf_yaw += dt * 0.45
                self._pf_render()
                delay = 40            # ~25 fps, dovoljno glatko a ne troši procesor
            self._pf_last = now
        except Exception:
            delay = 300
        try:
            self.after(delay, self._pf_anim)
        except Exception:
            pass

    def _pf_drag_start(self, e):
        self._pf_drag = e.x
        self._pf_moved = False

    def _pf_drag_move(self, e):
        if self._pf_drag is None:
            self._pf_drag = e.x
        if abs(e.x - self._pf_drag) > 1:
            self._pf_moved = True
        self._pf_yaw += (e.x - self._pf_drag) * 0.015
        self._pf_drag = e.x
        self._pf_pause = time.perf_counter() + 2.5
        self._pf_render()

    def _pf_drag_end(self, e):
        self._pf_drag = None
        self._pf_pause = time.perf_counter() + 2.5
        if not getattr(self, "_pf_moved", False):       # običan klik na lika = otvori Skin
            self.show("skin")

    def _refresh_profile_stats(self):
        try:
            days = self.cfg.get("playtime_days") or {}
            total = sum(int(v) for v in days.values())
            today = int(days.get(time.strftime("%Y-%m-%d"), 0))
            self._pf_vals["total"].configure(text=fmt_duration(total) if total else "0m")
            self._pf_vals["today"].configure(text=fmt_duration(today) if today else "0m")
        except Exception:
            pass

    def _profile_fit(self, h):
        full = h >= 752   # 7 stavki u meniju: kartica s likom tek kad ima mjesta
        if full == getattr(self, "_pf_full", True):
            return
        self._pf_full = full
        try:
            if full:
                self.avatar.pack(pady=(12, 4), before=self.avatar_name)
                self._pf_stats.pack(fill="x", padx=12, pady=(0, 10), before=self._pf_btn)
            else:
                self.avatar.pack_forget()
                self._pf_stats.pack_forget()
        except Exception:
            pass

    def refresh_statusbar(self):
        self.refresh_avatar()

    def _nav_icon_state(self, key, active):
        ic = getattr(self, "_nav_icons", {}).get(key)
        if ic:
            try:
                self.nav[key].configure(image=ic[1 if active else 0])
            except Exception:
                pass

    def show(self, key):
        prev = getattr(self, "current", None)
        animate = getattr(self, "_ready", False) and prev and prev != key
        for k, b in self.nav.items():
            active = k == key
            if animate and k in (key, prev):
                continue
            b.configure(fg_color=NAV_SEL if active else "transparent",
                        text_color=NAV_SEL_TEXT if active else MUTED)
            self._nav_icon_state(k, active)
        self.current = key
        if getattr(self, "rpc", None):
            self.rpc.page(key)
        page = self.pages[key]
        # samo trenutna stranica je prikazana; ostale se sklone (brže crtanje i nema "provirivanja" ispod)
        for k, p in self.pages.items():
            if k != key:
                try:
                    p.place_forget()
                    p.grid_remove()
                except Exception:
                    pass
        if animate:
            self._page_anim_end = time.perf_counter() + 0.3   # teški poslovi čekaju kraj prelaza
        page.refresh()
        if animate:
            self._page_anim(prev, key)
        else:
            page.place_forget()
            page.grid(row=0, column=0, sticky="nsew")
            page.tkraise()
        if self.toast.winfo_ismapped():
            self.toast.lift()

    def _page_anim(self, old, new):
        """Prelaz između stranica: nova stranica uklizne zdesna, a oznaka u meniju se pretopi."""
        if getattr(self, "_page_job", None):
            try:
                self.after_cancel(self._page_job)
            except Exception:
                pass
        t0 = time.perf_counter()
        DUR, DX = 0.3, 56
        self._page_anim_end = t0 + DUR
        ob, nb = self.nav[old], self.nav[new]
        page = self.pages[new]
        # stranica se pomera kao celina (place), bez menjanja veličine -> nema ponovnog raspoređivanja svih widgeta
        page.grid_forget()
        page.place(x=DX, y=0, relwidth=1, relheight=1)
        page.tkraise()
        if self.toast.winfo_ismapped():
            self.toast.lift()

        def tick():
            self._page_job = None
            raw = min(1.0, (time.perf_counter() - t0) / DUR)
            k = _ease_out(raw)
            try:
                if self.current == new:
                    page.place_configure(x=int(DX * (1 - k)))
                nb.configure(fg_color=_mix(PANEL, NAV_SEL, k), text_color=_mix(MUTED, NAV_SEL_TEXT, k))
                if self.current != old:
                    ob.configure(fg_color=_mix(NAV_SEL, PANEL, k), text_color=_mix(NAV_SEL_TEXT, MUTED, k))
            except Exception:
                raw = 1.0
            if raw < 1.0:
                self._page_job = self.after(14, tick)
                return
            try:
                if self.current == new:
                    page.place_forget()
                    page.grid(row=0, column=0, sticky="nsew")
                    if self.toast.winfo_ismapped():
                        self.toast.lift()
                for k2, b in self.nav.items():
                    active = k2 == self.current
                    b.configure(fg_color=NAV_SEL if active else "transparent",
                                text_color=NAV_SEL_TEXT if active else MUTED)
                    self._nav_icon_state(k2, active)
            except Exception:
                pass
        self._nav_icon_state(new, True)
        self._nav_icon_state(old, False)
        tick()

    # ----- dugme Igraj: animacija tokom pokretanja -----
    def _play_anim_start(self):
        self._play_t0 = time.perf_counter()
        self._prog_frac = 0.0
        if not getattr(self, "_play_job", None):
            self._play_tick()

    def _play_tick(self):
        self._play_job = None
        try:
            home = self.pages["home"]
            btn = home.play_btn
        except Exception:
            return
        t = time.perf_counter() - self._play_t0
        if getattr(self, "_launching", False):
            btn._anim_lock = True
            k = (math.sin(t * 5.0) + 1) / 2               # pulsira
            frac = getattr(self, "_prog_frac", 0.0)
            if 0.0 < frac < 0.999:
                text = f"⬇   {int(frac * 100)}%"
            else:
                text = "◐◓◑◒"[int(t * 8) % 4] + "   Pripremam"
            try:
                btn.configure(fg_color=_mix(EMERALD, EMERALD_DIM, k), text=text, text_color=ON_EMERALD)
                st = getattr(self, "_last_status", "")
                if st:
                    home.sub.configure(text=st)
            except Exception:
                return
            self._play_job = self.after(33, self._play_tick)
        elif getattr(self, "in_game", False):
            btn._anim_lock = True
            # kratko "pretapanje" u stanje U igri
            k = _ease_out(min(1.0, (time.perf_counter() - getattr(self, "_game_t0", 0)) / 0.4))
            try:
                btn.configure(fg_color=_mix(EMERALD, NAV_SEL, k), text="●   U igri",
                              text_color=_mix(ON_EMERALD, EMERALD, k))
            except Exception:
                return
            if k < 1.0:
                self._play_job = self.after(16, self._play_tick)
            else:
                try:
                    home._update_sub()
                except Exception:
                    pass
        else:
            self._play_reset()

    def _play_reset(self):
        try:
            home = self.pages["home"]
            home.play_btn._anim_lock = False
            home.play_btn.configure(fg_color=EMERALD, text="▶   Igraj", text_color=ON_EMERALD)
            home._update_sub()
        except Exception:
            pass

    # ----- thread-safe status -----
    def ui(self, fn, *args):
        self.after(0, fn, *args)

    def _toast_slide(self, target, then=None):
        """Obaveštenje glatko uklizne zdesna / iskliza nazad."""
        if getattr(self, "_toast_anim", None):
            try:
                self.after_cancel(self._toast_anim)
            except Exception:
                pass
        start = getattr(self, "_toast_x", target)
        t0 = time.perf_counter()

        def tick():
            self._toast_anim = None
            raw = min(1.0, (time.perf_counter() - t0) / 0.26)
            k = _ease_out(raw) if target > start else _ease_in_out(raw)
            self._toast_x = int(start + (target - start) * (_ease_out(raw) if target < start else k))
            try:
                self.toast.place(relx=1.0, rely=1.0, x=self._toast_x, y=-24, anchor="se")
                self.toast.lift()
            except Exception:
                return
            if raw < 1.0:
                self._toast_anim = self.after(14, tick)
            elif then:
                then()
        tick()

    def set_status(self, text, color=TEXT):
        self._last_status = str(text)[:60]
        self.status_text.configure(text=str(text)[:60], text_color=color)
        if not self.toast.winfo_ismapped() or getattr(self, "_toast_x", -24) != -24:
            if not self.toast.winfo_ismapped():
                self._toast_x = 360
            self._toast_slide(-24)
        self.toast.lift()
        if self._toast_job:
            self.after_cancel(self._toast_job)
        self._toast_job = self.after(4500, self._hide_toast)

    def set_max(self, m):
        self._max = max(int(m), 1)

    def set_progress(self, v):
        self._prog_frac = min(int(v) / self._max, 1)
        if getattr(self, "_prog_job", None) is None:
            self._prog_tick()

    def _prog_tick(self):
        """Traka napretka klizi do nove vrijednosti umjesto da skače."""
        self._prog_job = None
        try:
            cur = float(self.progress.get())
        except Exception:
            cur = 0.0
        target = getattr(self, "_prog_frac", 0.0)
        if target < cur - 0.001:          # nova faza (traka krenula ispočetka) -> bez animacije unazad
            self.progress.set(target)
            return
        nxt = cur + (target - cur) * 0.25
        if target - nxt < 0.002:
            nxt = target
        self.progress.set(nxt)
        if nxt < target:
            self._prog_job = self.after(16, self._prog_tick)

    def callbacks(self):
        return {
            "setStatus": lambda s: self.ui(self.set_status, s),
            "setProgress": lambda v: self.ui(self.set_progress, v),
            "setMax": lambda m: self.ui(self.set_max, m),
        }

    # ----- instance -----
    def instances(self):
        return self.cfg["instances"]

    def get_instance(self, name):
        for i in self.cfg["instances"]:
            if i["name"] == name:
                return i
        return self.cfg["instances"][0] if self.cfg["instances"] else None

    def save(self):
        try:
            self.accounts_sync()
        except Exception:
            pass
        save_config(self.cfg)

    # ----- više naloga -----
    @staticmethod
    def _acc_key(e):
        if e.get("type") == "ms":
            return ("ms", e.get("id"))
        return ("off", (e.get("name") or "").lower())

    def accounts_sync(self):
        """Trenutni nalog uvijek stoji u listi sačuvanih (s najsvježijim tokenom / skinom)."""
        lst = self.cfg.setdefault("accounts", [])
        acc = self.cfg.get("account")
        if acc:
            cur = dict(acc, type="ms")
        else:
            cur = {"type": "offline", "name": self.cfg.get("username") or "Steve",
                   "offline_skin": self.cfg.get("offline_skin"), "offline_cape": self.cfg.get("offline_cape"),
                   "offline_cosmetics": list(self.cfg.get("offline_cosmetics") or [])}
        k = self._acc_key(cur)
        for i, e in enumerate(lst):
            if self._acc_key(e) == k:
                lst[i] = cur
                break
        else:
            lst.append(cur)
        return lst

    def is_active_account(self, e):
        acc = self.cfg.get("account")
        if e.get("type") == "ms":
            return bool(acc) and acc.get("id") == e.get("id")
        return not acc and (self.cfg.get("username") or "").lower() == (e.get("name") or "").lower()

    def switch_account(self, e):
        if getattr(self, "in_game", False) or self.busy:
            self.set_status("Nalog možeš promijeniti kad zatvoriš igru", RED)
            return
        if self.is_active_account(e):
            return
        self.accounts_sync()
        if e.get("type") == "ms":
            self.cfg["account"] = {k: v for k, v in e.items() if k != "type"}
        else:
            self.cfg["account"] = None
            self.cfg["username"] = e.get("name") or "Steve"
            self.cfg["offline_skin"] = e.get("offline_skin")
            self.cfg["offline_cape"] = e.get("offline_cape")
            self.cfg["offline_cosmetics"] = list(e.get("offline_cosmetics") or [])
        self.save()
        self.refresh_avatar()
        self.set_status(f"Nalog: {e.get('name')} ✓", ACCENT_LIGHT)
        for key in ("settings", "skin"):
            try:
                if key == "settings" or self.current == key:
                    self.pages[key].refresh()
            except Exception:
                pass

    def remove_account(self, e):
        if self.is_active_account(e):
            if e.get("type") == "ms":
                self.ms_logout()
            else:
                self.set_status("Prvo pređi na drugi nalog pa obriši ovaj", RED)
                return
        lst = self.cfg.setdefault("accounts", [])
        self.cfg["accounts"] = [x for x in lst if self._acc_key(x) != self._acc_key(e)]
        self.save()
        try:
            self.pages["settings"]._update_account()
        except Exception:
            pass

    def add_ms_account(self, on_done=None):
        self.accounts_sync()

        def done(ok, info):
            self.save()
            self.refresh_avatar()
            try:
                self.pages["settings"]._update_account()
            except Exception:
                pass
            if on_done:
                on_done(ok, info)
        self.ms_login(done)

    def add_offline_account(self):
        dlg = ctk.CTkInputDialog(text="Ime offline igrača (3–16 slova, brojeva ili _):", title="Novi offline nalog",
                                 fg_color=PANEL, button_fg_color=ACCENT, button_hover_color=ACCENT_HOVER,
                                 button_text_color=ON_ACCENT, entry_fg_color=PANEL_2, entry_border_color=BORDER,
                                 entry_text_color=TEXT, text_color=TEXT)
        name = (dlg.get_input() or "").strip()
        if not name:
            return
        if not (3 <= len(name) <= 16) or not all(ch.isalnum() or ch == "_" for ch in name):
            self.set_status("Ime: 3–16 karaktera, slova, brojevi i _", RED)
            return
        self.switch_account({"type": "offline", "name": name})

    def account_menu(self, event=None):
        """Klik na ime u kartici profila: brza zamjena naloga, ko na Lunaru."""
        m = tkinter.Menu(self, tearoff=0, bg=PANEL_2, fg=TEXT, activebackground=BORDER, activeforeground=TEXT,
                         bd=0, relief="flat", font=("Segoe UI", 10))
        for e in self.accounts_sync():
            mark = "✓  " if self.is_active_account(e) else "     "
            kind = "Microsoft" if e.get("type") == "ms" else "Offline"
            m.add_command(label=f"{mark}{e.get('name')}   ·  {kind}", command=lambda x=e: self.switch_account(x))
        m.add_separator()
        m.add_command(label="+  Dodaj Microsoft nalog", command=self.add_ms_account)
        m.add_command(label="+  Dodaj offline nalog", command=self.add_offline_account)
        m.add_command(label="⚙  Upravljaj nalozima", command=lambda: self.show("settings"))
        try:
            x = event.x_root if event else self.avatar_name.winfo_rootx()
            y = event.y_root if event else self.avatar_name.winfo_rooty()
            m.tk_popup(x, y)
        finally:
            m.grab_release()

    # ----- Microsoft prijava -----
    def ms_login(self, on_done):
        client_id = ms_effective_client_id(self.cfg)
        MSLoginDialog(self, client_id, on_done)

    def ms_logout(self):
        acc = self.cfg.get("account")
        if acc:
            self.cfg["accounts"] = [x for x in self.cfg.get("accounts", [])
                                    if not (x.get("type") == "ms" and x.get("id") == acc.get("id"))]
        self.cfg["account"] = None
        self.save()
        self.refresh_avatar()
        self.refresh_statusbar()

    def auth_options(self):
        """Vrati (ime, uuid, token) za pokretanje; za Microsoft osveži token samo kad istekne."""
        acc = self.cfg.get("account")
        if not acc:
            name = self.cfg["username"] or "Steve"
            return name, offline_uuid(name), "0"
        if acc.get("access_token") and acc.get("expires_at", 0) > time.time():
            return acc["name"], acc["id"], acc["access_token"]
        self.ui(self.set_status, "Osvežavam Microsoft nalog…")
        try:
            cid = acc.get("client_id") or ms_effective_client_id(self.cfg)
            tok = ms_refresh_token(cid, acc["refresh_token"])
            data = minecraft_login(tok["access_token"], lambda t: self.ui(self.set_status, t), live=_is_live(cid))
        except MSAuthError as e:
            raise RuntimeError(f"{e} (Podešavanja → Nalog)")
        acc.update(name=data["name"], id=data["id"], access_token=data["access_token"],
                   expires_at=data["expires_at"], refresh_token=tok.get("refresh_token", acc["refresh_token"]))
        self.save()
        self.ui(self.refresh_avatar)
        return data["name"], data["id"], data["access_token"]

    def mc_token(self):
        """Važeći Minecraft token za premium nalog (osvježi ga ako je istekao)."""
        if not self.cfg.get("account"):
            raise MSAuthError("Nisi prijavljen Microsoft nalogom.")
        try:
            return self.auth_options()[2]
        except RuntimeError as e:
            raise MSAuthError(str(e))

    # ----- pokretanje igre -----
    def launch(self, inst):
        if self.busy or not inst:
            return
        if getattr(self, "in_game", False):
            self.set_status("Igra je već pokrenuta")
            return
        self.busy = True
        self._launching = True
        self._play_anim_start()
        if not inst.get("is_version"):
            self.cfg["selected"] = inst["name"]
            self.save()
        self.set_status(f"Pripremam {inst['name']}…")
        threading.Thread(target=self._launch_thread, args=(inst,), daemon=True).start()

    def _track_playtime(self, proc, started):
        """Broji koliko se igralo (za pločicu Zadnje igrano)."""
        try:
            proc.wait()
        except Exception:
            return
        secs = max(0, int(time.time() - started))
        crash = None
        try:
            out_f = getattr(proc, "_felyx_out", None)
            if out_f:
                out_f.close()
            crash = detect_crash(getattr(proc, "_felyx_dir", GAME_DIR), started, proc.returncode,
                                 GAME_OUT_LOG if out_f else None)
        except Exception:
            crash = None

        def save():
            days = self.cfg.setdefault("playtime_days", {})
            key = time.strftime("%Y-%m-%d", time.localtime(started))
            days[key] = int(days.get(key, 0)) + secs
            for k in sorted(days)[:-60]:
                days.pop(k, None)
            sess = self.cfg.get("last_session") or {}
            if sess.get("ts") == started:
                sess["seconds"] = secs
            self.save()
            try:
                self._refresh_profile_stats()
            except Exception:
                pass
            try:
                self.pages["home"]._update_stats()
            except Exception:
                pass

        def after_game():
            self.in_game = False
            self._play_reset()
            if getattr(self, "_game_hidden", False):
                # launcher se opet pojavi kad izađeš iz igre (kao kod ostalih launchera)
                self._game_hidden = False
                self.deiconify()
                self.lift()
                try:
                    self.attributes("-topmost", True)
                    self.after(400, lambda: self.attributes("-topmost", False))
                    self.focus_force()
                except Exception:
                    pass
            self.rpc.idle(self.player_name(), getattr(self, "current", "home"), reset=True)
            if crash:
                self.set_status(f"Igra se srušila: {crash['title']}", RED)
                try:
                    CrashDialog(self, crash, getattr(proc, "_felyx_inst", None))
                except Exception:
                    pass
            else:
                self.set_status("Igra je zatvorena")

        try:
            self.ui(save)
            self.ui(after_game)
        except Exception:
            pass

    def _launch_thread(self, inst):
        try:
            mc = inst["version"]
            cb = self.callbacks()
            version_id = mc
            # Vanilla prvo (skida i Javu koja ide uz tu verziju)
            mll.install.install_minecraft_version(mc, str(MC_DIR), callback=cb)
            if inst["loader"] != "vanilla":
                self.ui(self.set_status, f"Pripremam {LOADER_NAME.get(inst['loader'], inst['loader'])}…")
                version_id = install_loader(mc, inst["loader"], cb, inst.get("loader_version"))

            game_dir = instance_dir(inst)
            game_dir.mkdir(parents=True, exist_ok=True)
            try:
                link_saves(game_dir)
            except Exception:
                pass
            name, player_uuid, token = self.auth_options()
            jvm, ram = build_jvm_args(self.cfg)
            try:
                jvm = skin_jvm_args(self.cfg, name, player_uuid, lambda t: self.ui(self.set_status, t)) + jvm
            except Exception as e:
                self.ui(self.set_status, f"Skin nije učitan ({e}), igra kreće bez njega", RED)
            apply_game_options(game_dir, self.cfg)
            if self.cfg.get("felyx_pack", True):
                try:
                    build_felyx_pack(game_dir, mc)
                except Exception as e:
                    self.ui(self.set_status, f"FELYX meni nije postavljen ({e})", RED)
            options = {
                "username": name,
                "uuid": player_uuid,
                "token": token,
                "jvmArguments": jvm,
                "gameDirectory": str(game_dir),
                "launcherName": APP_NAME,
                "launcherVersion": APP_VERSION,
            }
            jp = self.cfg.get("java_path", "").strip()
            if jp:
                if not Path(jp).exists():
                    raise RuntimeError(f"Java nije nađena: {jp} (obriši putanju u Podešavanjima za automatsku)")
                options["executablePath"] = jp
            if self.cfg.get("res_custom") and not self.cfg.get("fullscreen"):
                options["customResolution"] = True
                options["resolutionWidth"] = str(int(self.cfg.get("res_w", 1280)))
                options["resolutionHeight"] = str(int(self.cfg.get("res_h", 720)))
            cmd = mll.command.get_minecraft_command(version_id, str(MC_DIR), options)

            self.ui(self.set_status, "Pokrećem Minecraft…")
            self.ui(self.progress.set, 1)
            flags = 0
            if os.name == "nt" and not self.cfg.get("show_console"):
                flags = subprocess.CREATE_NO_WINDOW
            out_f = None
            if not self.cfg.get("show_console"):
                # izlaz igre ide u fajl, da crash ekran zna zašto je pukla (i kad Java pukne prije Minecraft loga)
                try:
                    LOG_DIR.mkdir(parents=True, exist_ok=True)
                    out_f = open(GAME_OUT_LOG, "w", encoding="utf-8", errors="replace")
                except Exception:
                    out_f = None
            proc = subprocess.Popen(cmd, cwd=str(game_dir), creationflags=flags,
                                    stdout=out_f, stderr=subprocess.STDOUT if out_f else None)
            proc._felyx_out = out_f
            proc._felyx_dir = game_dir
            proc._felyx_inst = inst
            self._game_t0 = time.perf_counter()
            self.in_game = True

            inst["last_played"] = time.time()
            self.cfg["last_session"] = {"version": inst["version"], "loader": inst["loader"],
                                        "label": inst["name"] if inst.get("modpack") else None,
                                        "ts": inst["last_played"], "seconds": 0}
            threading.Thread(target=self._track_playtime, args=(proc, inst["last_played"]), daemon=True).start()
            if self.cfg.get("felyx_pack", True):
                # FELYX logo i ime i u samom Minecraft prozoru (ikonica + naslov)
                threading.Thread(target=brand_game_window, args=(proc,), daemon=True).start()
            if inst.get("modpack"):
                rec = (self.cfg.get("modpacks") or {}).get(inst["modpack"])
                if rec:
                    rec["last_played"] = inst["last_played"]
            elif inst.get("is_version"):
                self.cfg["last_vanilla"] = {"version": inst["version"], "ts": inst["last_played"]}
            self.save()
            self.ui(self.pages["versions"].refresh)
            self.ui(self.pages["home"].refresh)
            if inst.get("modpack"):
                self.ui(self.pages["modpacks"].refresh_mine)
            loader = LOADER_NAME.get(inst["loader"], inst["loader"])
            title = inst["name"] if inst.get("modpack") else (
                inst["version"] if inst["loader"] == "vanilla" else f"{inst['version']} · {loader}")
            self.rpc.playing(title, inst["last_played"])
            if self.cfg.get("close_on_launch"):
                # sakrij launcher dok traje igra (Discord status i vreme igranja i dalje rade), pa ga opet pokaži
                self._game_hidden = True
                self.ui(self.withdraw)
            else:
                self.ui(self.set_status, f"Igra je pokrenuta ✓  ({ram} GB RAM)")
        except Exception as e:
            self.ui(self.set_status, f"Greška: {e}", RED)
        finally:
            self.busy = False
            self._launching = False
            self.ui(self._play_tick)


# ---------- Microsoft prijava: prozor ----------
def open_file(path):
    """Otvori fajl (sliku, log) programom koji je podešen na računaru."""
    path = str(path)
    if sys.platform.startswith("win"):
        os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


# ---------- Crash ekran: šta je srušilo igru i kako to popraviti ----------
LOG_DIR = BASE / "logs"
GAME_OUT_LOG = LOG_DIR / "igra-izlaz.log"


def _tail_text(path, lines=400, max_bytes=600_000):
    try:
        p = Path(path)
        with open(p, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - max_bytes))
            data = fh.read().decode("utf-8", "replace")
        return "\n".join(data.splitlines()[-lines:])
    except Exception:
        return ""


def _newest(folder, pattern, since):
    try:
        files = [f for f in Path(folder).glob(pattern) if f.stat().st_mtime >= since]
        return max(files, key=lambda f: f.stat().st_mtime) if files else None
    except Exception:
        return None


def diagnose_crash(text):
    """Prepozna najčešće uzroke. Vrati (naslov, objašnjenje, popravka, detalj)."""
    t = text or ""
    low = t.lower()
    detail = ""
    m = re.search(r"^Description: (.+)$", t, re.M)
    if m:
        detail = m.group(1).strip()
    mod = None
    for pat in (r"Suspected Mods?: ([^\n,]+)", r"from mod ([A-Za-z0-9_\-]+)", r"Mod File: .*?([A-Za-z0-9_\-\.]+\.jar)"):
        mm = re.search(pat, t)
        if mm and "None" not in mm.group(1) and "Unknown" not in mm.group(1):
            mod = mm.group(1).strip()
            break
    if "outofmemoryerror" in low:
        return ("Igri je nestalo RAM-a",
                "Minecraft je potrošio sav RAM koji mu je launcher dao. Daj mu više pa pokreni ponovo.", "ram_up", detail)
    if ("could not reserve enough space" in low or "invalid maximum heap size" in low
            or "initial heap size set to a larger value" in low):
        return ("Previše RAM-a za ovu Javu",
                "Java nije mogla zauzeti toliko RAM-a (malo slobodne memorije ili 32-bitna Java). Smanji RAM.", "ram_down", detail)
    if "unrecognized vm option" in low or "unrecognized option" in low or "could not create the java virtual machine" in low:
        return ("Pogrešan JVM argument",
                "Neki od tvojih JVM argumenata ova Java ne razumije. Obriši ih i pokreni ponovo.", "jvm_reset", detail)
    if "unsupportedclassversionerror" in low or "compiled by a more recent version of the java runtime" in low:
        return ("Pogrešna verzija Jave",
                "Ova verzija igre ili neki mod traži noviju Javu. Vrati automatsku Javu, launcher će sam skinuti pravu.", "java_auto", detail)
    if ("incompatible mods found" in low or "incompatible mod set" in low
            or "missing or unsupported mandatory dependencies" in low or "mod resolution failed" in low):
        lines = [l.strip(" \t-") for l in t.splitlines()
                 if re.search(r"(requires|Replace mod|Remove mod|Install|is incompatible|breaks)", l)][:4]
        extra = ("\n" + "\n".join("• " + l[:110] for l in lines)) if lines else ""
        return ("Modovi se ne slažu",
                "Nekom modu fali drugi mod ili nije za ovu verziju igre." + extra, "mods", detail)
    if "mixinapplyerror" in low or "invalidmixinexception" in low or "mixin apply failed" in low:
        return (f"Mod {mod} ruši igru" if mod else "Jedan mod ruši igru",
                "Mod se ne slaže s ovom verzijom igre ili s drugim modom. Izbaci ga ili nađi noviju verziju.", "mods", detail)
    if "nosuchmethoderror" in low or "noclassdeffounderror" in low or "classnotfoundexception" in low:
        if mod or "fabric" in low or "forge" in low or "quilt" in low:
            return (f"Mod {mod} nije za ovu verziju" if mod else "Neki mod nije za ovu verziju",
                    "Mod traži drugu verziju igre ili mod koji fali. Ažuriraj ga u tabu Modovi ili ga izbaci.", "mods", detail)
    if ("pixel format not accelerated" in low or "does not appear to support opengl" in low
            or "glfw error 65542" in low or "glfw error 65543" in low or "couldn't set pixel format" in low):
        return ("Problem s grafičkom karticom",
                "Drajver grafičke ne podržava OpenGL koji igra treba. Ažuriraj drajver grafičke kartice.", "driver", detail)
    if "exception_access_violation" in low:
        if re.search(r"atio6axx|nvoglv|ig\d+icd|amdvlk|lwjgl", low):
            return ("Drajver grafičke je srušio igru",
                    "Java se srušila u drajveru grafičke kartice. Ažuriraj drajver pa probaj opet.", "driver", detail)
        return ("Java se srušila", "Greška se desila u samoj Javi. Probaj automatsku Javu ili manje RAM-a.", "java_auto", detail)
    if "exception in server tick loop" in low or "ticking entity" in low or "ticking block entity" in low:
        return ("Greška u svijetu",
                "Nešto u svijetu (entitet ili blok) ruši igru. Napravi kopiju svijeta (.felyx/svjetovi), pa probaj bez modova.", "worlds", detail)
    if mod:
        return (f"Vjerovatno mod {mod}", "Crash report pokazuje na ovaj mod. Izbaci ga ili ga ažuriraj pa probaj opet.", "mods", detail)
    return ("Igra se srušila",
            "Nisam prepoznao tačan uzrok. Kopiraj log i pošalji ga nekome ko zna, ili probaj bez modova.", None, detail)


def detect_crash(game_dir, started, rc, out_path=None):
    """Poslije igre: da li se srušila? Ako jeste, sakupi logove i prepoznaj uzrok."""
    game_dir = Path(game_dir)
    since = started - 3
    report = _newest(game_dir / "crash-reports", "crash-*.txt", since)
    hs_err = _newest(game_dir, "hs_err_pid*.log", since)
    latest = game_dir / "logs" / "latest.log"
    latest_txt = ""
    try:
        if latest.exists() and latest.stat().st_mtime >= since:
            latest_txt = _tail_text(latest, 300)
    except Exception:
        pass
    out_txt = _tail_text(out_path, 300) if out_path else ""
    crashed = (rc not in (0, None)) or report is not None or hs_err is not None
    if not crashed:
        return None
    parts = []
    if report:
        parts.append(_tail_text(report, 800))
    if hs_err:
        parts.append(_tail_text(hs_err, 120))
    if out_txt:
        parts.append(out_txt)
    if latest_txt and latest_txt not in out_txt:
        parts.append(latest_txt)
    text = "\n\n".join(p for p in parts if p)
    title, why, fix, detail = diagnose_crash(text)
    return {"rc": rc, "title": title, "why": why, "fix": fix, "detail": detail, "log": text,
            "file": report or hs_err or (latest if latest_txt else (out_path if out_txt else None)),
            "game_dir": game_dir}


# ---------- Svjetovi i screenshotovi ----------
BACKUP_DIR = BASE / "backups"
WORLDS_DIR = BASE / "svjetovi"   # SVI svjetovi su ovdje; "saves" u svakom folderu igre je samo prečica (junction) na ovaj folder
SHOTS_DIR = BASE / "screenshotovi"   # isto za screenshotove
SHARED_DIRS = (("saves", WORLDS_DIR), ("screenshots", SHOTS_DIR))


def _same_dir(a, b):
    try:
        return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))
    except Exception:
        return False


def _unlink_dir_link(p):
    """Skloni prečicu (junction/symlink) bez diranja onoga na šta pokazuje."""
    try:
        os.unlink(p)
    except Exception:
        try:
            os.rmdir(p)   # junction na Windowsu se briše kao prazan folder
        except Exception:
            pass


def link_saves(game_dir):
    """Svjetovi i screenshotovi svih verzija idu u .felyx/svjetovi i .felyx/screenshotovi."""
    ok = True
    for sub, target in SHARED_DIRS:
        try:
            ok = _link_shared(game_dir, sub, target) and ok
        except Exception:
            ok = False
    return ok


def unlink_shared(game_dir):
    """Prije brisanja foldera igre: skloni prečice da se svjetovi/screenshotovi ne obrišu."""
    for sub, target in SHARED_DIRS:
        p = Path(game_dir) / sub
        if os.path.lexists(p) and _same_dir(p, target):
            _unlink_dir_link(p)


def _link_shared(game_dir, sub, WORLDS_DIR):
    """Napravi da <folder igre>/<sub> pokazuje na zajednički folder.
    Postojeći fajlovi se prvo prebace tamo (ništa se ne briše)."""
    WORLDS_DIR.mkdir(parents=True, exist_ok=True)
    game_dir = Path(game_dir)
    game_dir.mkdir(parents=True, exist_ok=True)
    saves = game_dir / sub
    if os.path.lexists(saves) and _same_dir(saves, WORLDS_DIR):
        return True
    if os.path.islink(saves) or (os.path.lexists(saves) and not saves.exists()):
        _unlink_dir_link(saves)          # stara/pokvarena prečica
    elif saves.is_dir():
        for w in list(saves.iterdir()):  # prebaci svjetove
            dest = WORLDS_DIR / w.name
            i = 2
            while dest.exists():
                dest = WORLDS_DIR / f"{w.name} ({i})"
                i += 1
            try:
                shutil.move(str(w), str(dest))
            except Exception:
                pass
        try:
            saves.rmdir()
        except Exception:
            return False                 # nešto nije moglo da se prebaci: ostavi kako je
    try:
        if os.name == "nt":
            # junction ne traži administratora (za razliku od symlinka)
            subprocess.run(["cmd", "/c", "mklink", "/J", str(saves), str(WORLDS_DIR)],
                           capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            os.symlink(str(WORLDS_DIR), str(saves), target_is_directory=True)
    except Exception:
        pass
    if os.path.lexists(saves) and _same_dir(saves, WORLDS_DIR):
        return True
    saves.mkdir(exist_ok=True)           # nije išlo: bar da igra ima svoj saves
    return False


def link_all_saves(cfg):
    """Pri pokretanju launchera: svi postojeći folderi igre dijele .felyx/svjetovi i .felyx/screenshotovi."""
    for _sub, d in SHARED_DIRS:
        d.mkdir(parents=True, exist_ok=True)
    dirs = [GAME_DIR] + [instance_dir(i) for i in cfg.get("instances", [])]
    if INST_DIR.exists():
        dirs += [d for d in INST_DIR.iterdir() if d.is_dir()]
    try:
        dirs += [Path(r["dir"]) for r in (cfg.get("modpacks") or {}).values() if r.get("dir")]
        if MODPACK_DIR.exists():
            dirs += [d for d in MODPACK_DIR.iterdir() if d.is_dir()]
    except Exception:
        pass
    seen = set()
    for d in dirs:
        k = os.path.normcase(str(d))
        if k in seen or not Path(d).exists():
            continue
        seen.add(k)
        try:
            link_saves(d)
        except Exception:
            pass


def game_folders(cfg):
    """Svi folderi igre: zajednički za obične verzije + svaka instanca/modpack."""
    out, seen = [], set()
    for label, path in [("Obične verzije", GAME_DIR)] + [(i.get("name", "?"), instance_dir(i))
                                                       for i in cfg.get("instances", [])]:
        key = str(Path(path).resolve()) if Path(path).exists() else str(path)
        if key in seen:
            continue
        seen.add(key)
        out.append((label, Path(path)))
    return out


def world_level_name(world):
    """Pravo ime svijeta iz level.dat (LevelName), bez cijelog NBT čitača."""
    try:
        import gzip
        raw = gzip.decompress((Path(world) / "level.dat").read_bytes())
        i = raw.find(b"\x08\x00\x09LevelName")
        if i >= 0:
            j = i + 12
            n = int.from_bytes(raw[j:j + 2], "big")
            name = raw[j + 2:j + 2 + n].decode("utf-8", "replace").strip()
            if name:
                return name
    except Exception:
        pass
    return Path(world).name


def folder_size(path):
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1024


def _safe_name(s):
    return re.sub(r"[^\w\-. ]+", "_", s).strip() or "svijet"


def world_backups(folder_label, world):
    d = BACKUP_DIR / _safe_name(folder_label)
    try:
        return sorted(d.glob(_safe_name(Path(world).name) + "-*.zip"))
    except Exception:
        return []


def backup_world(folder_label, world, progress=None):
    """Zipuje svijet u ~/.felyx/backups/<folder>/<svijet>-datum.zip. Vrati putanju."""
    import zipfile
    world = Path(world)
    d = BACKUP_DIR / _safe_name(folder_label)
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"{_safe_name(world.name)}-{time.strftime('%Y-%m-%d_%H-%M-%S')}.zip"
    files = []
    for root, _dirs, fs in os.walk(world):
        for f in fs:
            if f != "session.lock":
                files.append(Path(root) / f)
    tmp = out.with_suffix(".part")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for k, f in enumerate(files):
            try:
                z.write(f, Path(world.name) / f.relative_to(world))
            except (OSError, PermissionError):
                pass            # fajl zaključan dok igra radi: preskoči ga
            if progress and (k % 25 == 0 or k == len(files) - 1):
                progress((k + 1) / max(1, len(files)))
    tmp.replace(out)
    return out


def shared_worlds():
    try:
        return sorted([d for d in WORLDS_DIR.iterdir() if (d / "level.dat").exists()], key=lambda d: d.name.lower())
    except Exception:
        return []


def backup_all_worlds(progress=None):
    """Zipuje svaki svijet iz .felyx/svjetovi u .felyx/backups/svjetovi. Vrati (broj, folder)."""
    worlds = shared_worlds()
    for i, w in enumerate(worlds):
        backup_world("svjetovi", w, (lambda f, i=i: progress((i + f) / len(worlds), w)) if progress else None)
    return len(worlds), BACKUP_DIR / "svjetovi"


# ---------- Auto-update launchera ----------
# Stavi ovdje link do version.json (npr. GitHub raw). Prazno = provjera je ugašena.
# version.json:  {"version": "3.1", "url": "https://.../felyx_launcher.py", "notes": "Šta je novo", "sha256": "(opciono)"}
UPDATE_URL = "https://raw.githubusercontent.com/alminbrzika40-stack/felyx/main/version.json"


def _ver_tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:4]) or (0,)


def update_url(cfg):
    return (cfg.get("update_url") or UPDATE_URL or "").strip()


def check_update(cfg):
    """Vrati info o novoj verziji ili None. Baci grešku ako nema interneta / loš link."""
    url = update_url(cfg)
    if not url:
        return None
    sep = "&" if "?" in url else "?"
    info = http_json(f"{url}{sep}t={int(time.time())}")     # bez keša
    if not info.get("version") or not info.get("url"):
        raise RuntimeError("version.json nema 'version' i 'url'")
    return info if _ver_tuple(info["version"]) > _ver_tuple(APP_VERSION) else None


def launcher_file():
    if getattr(sys, "frozen", False):
        return None          # .exe build se ažurira preko novog setupa
    return Path(os.path.abspath(__file__))


# .exe verzija: skine novi FELYX_Setup.exe (GitHub Releases) i pokrene ga
SETUP_URL = "https://github.com/alminbrzika40-stack/felyx/releases/latest/download/FELYX_Setup.exe"


def apply_exe_update(info):
    url = (info.get("setup_url") or SETUP_URL).strip()
    folder = Path(os.environ.get("TEMP") or BACKUP_DIR) / "felyx_update"
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / "FELYX_Setup.exe.part"
    dst = folder / f"FELYX_Setup_{info['version']}.exe"
    download(url, tmp)
    data = tmp.read_bytes()
    if len(data) < 1_000_000 or data[:2] != b"MZ":
        tmp.unlink()
        raise RuntimeError("skinuti setup nije ispravan (provjeri FELYX_Setup.exe na GitHub Releases)")
    want = info.get("setup_sha256")
    if want and hashlib.sha256(data).hexdigest().lower() != str(want).lower():
        tmp.unlink()
        raise RuntimeError("skinuti setup je oštećen (sha256 se ne poklapa)")
    os.replace(tmp, dst)
    return dst


def apply_update(info):
    """Skine novu verziju, provjeri je i zamijeni ovaj fajl (stari ide u backups). Vrati putanju."""
    me = launcher_file()
    if not me:
        return apply_exe_update(info)
    tmp = me.with_name(me.stem + ".novo.py")
    download(info["url"], tmp)
    data = tmp.read_bytes()
    if info.get("sha256") and hashlib.sha256(data).hexdigest().lower() != str(info["sha256"]).lower():
        tmp.unlink()
        raise RuntimeError("skinuti fajl je oštećen (sha256 se ne poklapa)")
    try:
        compile(data.decode("utf-8"), str(tmp), "exec")   # neće zamijeniti launcher pokvarenim fajlom
    except Exception as e:
        tmp.unlink()
        raise RuntimeError(f"nova verzija ima grešku ({e})")
    old = BACKUP_DIR / "launcher" / f"felyx_launcher-{APP_VERSION}.py"
    old.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(me, old)
    os.replace(tmp, me)
    return me


def restart_launcher(path):
    flags = 0
    if os.name == "nt":
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    if str(path).lower().endswith(".exe"):
        # tihi setup: pokaže samo traku, zamijeni FELYX.exe i sam ga opet upali (nalozi i svjetovi ostaju u .felyx)
        cmd = [str(path), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS", "/NOCANCEL"]
    else:
        cmd = [sys.executable, str(path)]
    subprocess.Popen(cmd, cwd=str(Path(path).parent), creationflags=flags, close_fds=True)


class UpdateDialog(ctk.CTkToplevel):
    """Nova verzija launchera: šta je novo, Ažuriraj i restartuj / Kasnije / Preskoči."""

    W, H = 480, 360

    def __init__(self, app, info):
        super().__init__(app)
        self.app, self.info = app, info
        self.title("FELYX · Nova verzija")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        app.update_idletasks()
        x = app.winfo_rootx() + (app.winfo_width() - self.W) // 2
        y = app.winfo_rooty() + (app.winfo_height() - self.H) // 2
        self.geometry(f"{self.W}x{self.H}+{max(0, x)}+{max(0, y)}")
        self.transient(app)
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Escape>", lambda e: self.destroy())
        try:
            style_window(self)
        except Exception:
            pass
        box = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=22, border_width=1, border_color=BORDER)
        box.pack(fill="both", expand=True, padx=16, pady=16)
        head = ctk.CTkFrame(box, fg_color="transparent")
        head.pack(fill="x", padx=24, pady=(22, 0))
        ctk.CTkFrame(head, fg_color=EMERALD, width=12, height=12, corner_radius=6).pack(side="left", pady=4)
        ctk.CTkLabel(head, text=f"FELYX {info['version']} je izašao", font=font(18, True),
                     text_color=TEXT).pack(side="left", padx=10)
        ctk.CTkLabel(box, text=f"Ti imaš {APP_VERSION}", font=font(12), text_color=MUTED).pack(anchor="w", padx=26, pady=(4, 8))
        notes = ctk.CTkTextbox(box, height=150, corner_radius=12, fg_color=PANEL_2, border_width=1,
                               border_color=BORDER, text_color=TEXT, font=font(12), wrap="word")
        notes.pack(fill="both", expand=True, padx=24)
        notes.insert("end", info.get("notes") or "Popravke i poboljšanja.")
        notes.configure(state="disabled")
        self.msg = ctk.CTkLabel(box, text="", font=font(11), text_color=ACCENT, height=16)
        self.msg.pack(anchor="w", padx=26, pady=(6, 0))
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(4, 20))
        self.go = emerald_button(row, "Ažuriraj i restartuj", self._update, height=38)
        self.go.pack(side="left")
        ghost_button(row, "Kasnije", self.destroy, height=38, size=12).pack(side="left", padx=(8, 0))
        ghost_button(row, "Preskoči ovu", self._skip, height=38, size=12).pack(side="right")
        try:
            window_fade(self, True)
        except Exception:
            pass
        self.after(50, self.lift)

    def _skip(self):
        self.app.cfg["skip_update"] = self.info["version"]
        self.app.save()
        self.destroy()

    def _update(self):
        if getattr(self.app, "in_game", False):
            self.msg.configure(text="Zatvori igru pa ažuriraj.", text_color=RED)
            return
        self.go.configure(text="Skidam…", state="disabled")
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self):
        try:
            path = apply_update(self.info)
        except Exception as e:
            err = str(e)
            self.app.ui(lambda: (self.msg.configure(text=f"Nije uspjelo: {err}", text_color=RED),
                                 self.go.configure(text="Probaj opet", state="normal")))
            return
        def done():
            self.msg.configure(text="Gotovo ✓  Instaliram novu verziju…" if str(path).lower().endswith(".exe")
                               else "Gotovo ✓  Restartujem…", text_color=EMERALD)
            self.after(600, lambda: (restart_launcher(path), self.app._quit()))
        self.app.ui(done)


class MSLoginDialog(ctk.CTkToplevel):
    """Uredan prozor za prijavu: pokaže kod, otvori microsoft.com/link, prati status uživo."""

    W, H = 440, 470

    def __init__(self, app, client_id, on_done):
        super().__init__(app)
        self.app, self.client_id, self.on_done = app, client_id, on_done
        self.cancel = threading.Event()
        self.finished = False
        self.ok_data = None
        self.reported = False
        self.code = ""
        self.link = "https://www.microsoft.com/link"
        self.title("Prijava · Microsoft")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        app.update_idletasks()
        x = app.winfo_rootx() + (app.winfo_width() - self.W) // 2
        y = app.winfo_rooty() + (app.winfo_height() - self.H) // 2
        self.geometry(f"{self.W}x{self.H}+{max(0, x)}+{max(0, y)}")
        self.transient(app)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        try:
            style_window(self)
        except Exception:
            pass

        box = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=22, border_width=1, border_color=BORDER)
        box.pack(fill="both", expand=True, padx=16, pady=16)

        head = ctk.CTkFrame(box, fg_color="transparent")
        head.pack(fill="x", padx=24, pady=(22, 0))
        logo = ctk.CTkFrame(head, fg_color="transparent", width=28, height=28)
        logo.pack(side="left")
        for i, col in enumerate(("#f25022", "#7fba00", "#00a4ef", "#ffb900")):
            ctk.CTkFrame(logo, fg_color=col, width=13, height=13, corner_radius=2).place(
                x=(i % 2) * 15, y=(i // 2) * 15)
        ctk.CTkLabel(head, text="Prijava sa Microsoft nalogom", font=font(17, True),
                     text_color=TEXT).pack(side="left", padx=12)

        self.step = ctk.CTkLabel(box, text="1. Kopiraj kod   2. Otvori stranicu   3. Nalepi kod i potvrdi",
                                 font=font(12), text_color=MUTED)
        self.step.pack(anchor="w", padx=24, pady=(14, 0))

        codebox = ctk.CTkFrame(box, fg_color=PANEL_2, corner_radius=18, border_width=1, border_color=ACCENT_DARK)
        codebox.pack(fill="x", padx=24, pady=(16, 0))
        ctk.CTkLabel(codebox, text="TVOJ KOD", font=font(10, True), text_color=ACCENT_LIGHT).pack(pady=(16, 0))
        self.code_lbl = ctk.CTkLabel(codebox, text="· · · · · · · ·",
                                     font=ctk.CTkFont(family="Consolas", size=34, weight="bold"),
                                     text_color=TEXT)
        self.code_lbl.pack(pady=(2, 4))
        self.copy_hint = ctk.CTkLabel(codebox, text="", font=font(11), text_color=MUTED)
        self.copy_hint.pack(pady=(0, 14))
        self.code_lbl.bind("<Button-1>", lambda e: self._copy())

        self.open_btn = accent_button(box, "Kopiraj kod i otvori stranicu", self._open, height=44)
        self.open_btn.configure(state="disabled", font=font(14, True))
        self.open_btn.pack(fill="x", padx=24, pady=(18, 0))

        srow = ctk.CTkFrame(box, fg_color="transparent")
        srow.pack(fill="x", padx=24, pady=(16, 0))
        self.dot = ctk.CTkLabel(srow, text="●", font=font(12), text_color=ACCENT, width=14)
        self.dot.pack(side="left")
        self.status = ctk.CTkLabel(srow, text="Tražim kod od Microsofta…", font=font(12, True),
                                   text_color=TEXT, anchor="w", justify="left", wraplength=340)
        self.status.pack(side="left", fill="x", expand=True, padx=(6, 0))
        self.bar = SmoothProgressBar(box, height=5, corner_radius=3, progress_color=ACCENT,
                                      fg_color=BORDER, mode="indeterminate")
        self.bar.pack(fill="x", padx=24, pady=(10, 0))
        self.bar.start()

        bottom = ctk.CTkFrame(box, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=24, pady=(0, 18))
        self.timer = ctk.CTkLabel(bottom, text="", font=font(11), text_color=MUTED)
        self.timer.pack(side="left")
        self.cancel_btn = ghost_button(bottom, "Otkaži", self.close, width=90, height=32)
        self.cancel_btn.pack(side="right")

        self._expires = 0
        self._pulse_on = True
        self._pulse()
        window_fade(self, True, dur=0.22, dy=14)
        self.after(150, self._grab)
        threading.Thread(target=self._worker, daemon=True).start()

    # --- UI pomoćnici ---
    def _grab(self):
        try:
            self.grab_set()
            self.focus_force()
        except Exception:
            pass

    def _alive(self):
        try:
            return bool(self.winfo_exists())
        except Exception:
            return False

    def _ui(self, fn, *a):
        if self._alive():
            self.app.ui(lambda: self._alive() and fn(*a))

    def _set_status(self, text, color=TEXT):
        self.status.configure(text=text, text_color=color)

    def _pulse(self):
        if not self._alive() or self.finished:
            return
        self._pulse_on = not self._pulse_on
        self.dot.configure(text_color=ACCENT if self._pulse_on else ACCENT_DARK)
        if self._expires:
            left = max(0, int(self._expires - time.time()))
            self.timer.configure(text=f"Kod važi još {left // 60}:{left % 60:02d}")
        self.after(600, self._pulse)

    def _copy(self):
        if not self.code:
            return
        self.clipboard_clear()
        self.clipboard_append(self.code)
        self.copy_hint.configure(text="Kopirano ✓", text_color=ACCENT_LIGHT)
        self.after(2000, lambda: self._alive() and self.copy_hint.configure(
            text="klikni na kod da ga kopiraš", text_color=MUTED))

    def _open(self):
        self._copy()
        webbrowser.open(self.link)
        self.open_btn.configure(text="Otvori stranicu ponovo")
        self._set_status("Nalepi kod u browseru i potvrdi nalog…")

    def _show_code(self, dc):
        self.code = dc["user_code"]
        self.link = dc.get("verification_uri") or self.link
        self._expires = time.time() + int(dc.get("expires_in", 900))
        self.code_lbl.configure(text=self.code, text_color=TEXT)
        self.copy_hint.configure(text="klikni na kod da ga kopiraš")
        self.open_btn.configure(state="normal")
        self._set_status("Čekam da potvrdiš prijavu u browseru…")

    def _success(self, data):
        self.finished = True
        self.ok_data = data
        self.bar.stop()
        self.bar.configure(mode="determinate")
        self.bar.set(1)
        self.dot.configure(text="✓", text_color="#4ade80")
        self._set_status(f"Prijavljen kao {data['name']}", "#4ade80")
        self.code_lbl.configure(text=data["name"], font=font(28, True))
        self.copy_hint.configure(text="Minecraft: Java Edition ✓", text_color=ACCENT_LIGHT)
        self.open_btn.configure(state="disabled", text="Spremno za igru")
        self.timer.configure(text="")
        self.cancel_btn.configure(text="Zatvori")
        self.after(1400, self._finish_ok, data)

    def _finish_ok(self, data):
        self._release()
        if not self.reported:
            self.reported = True
            self.on_done(True, data["name"])

    def _fail(self, msg):
        self.finished = True
        self.bar.stop()
        self.bar.configure(mode="determinate", progress_color=RED)
        self.bar.set(1)
        self.dot.configure(text="✕", text_color=RED)
        self._set_status(msg, RED)
        self.timer.configure(text="")
        self.open_btn.configure(state="normal", text="Pokušaj ponovo", command=self._retry)
        self.cancel_btn.configure(text="Zatvori")
        self.app.set_status(f"Prijava nije uspela: {msg}", RED)
        self.on_done(False, msg)

    def _retry(self):
        app, cid, cb = self.app, self.client_id, self.on_done
        self._release()
        MSLoginDialog(app, cid, cb)

    def _release(self):
        if getattr(self, "_closing", False):
            return
        self._closing = True
        try:
            self.grab_release()
        except Exception:
            pass

        def gone():
            try:
                self.destroy()
            except Exception:
                pass
        window_fade(self, False, dur=0.16, dy=10, then=gone)

    def close(self):
        self.cancel.set()
        was_done = self.finished
        self._release()
        if self.ok_data and not self.reported:
            self.reported = True
            self.on_done(True, self.ok_data["name"])
        elif not was_done:
            self.on_done(False, "Prijava otkazana")

    # --- rad u pozadini ---
    def _worker(self):
        try:
            dc = ms_device_code(self.client_id)
            self._ui(self._show_code, dc)
            tok = ms_poll_token(self.client_id, dc, self.cancel)
            data = minecraft_login(tok["access_token"], lambda t: self._ui(self._set_status, t),
                                   live=_is_live(self.client_id))
            if self.cancel.is_set():
                return
            self.app.cfg["account"] = {"name": data["name"], "id": data["id"], "client_id": self.client_id,
                                       "refresh_token": tok.get("refresh_token", ""),
                                       "access_token": data["access_token"],
                                       "expires_at": data["expires_at"]}
            self.app.save()
            self.app.ui(self.app.set_status, f"Prijavljen kao {data['name']} ✓")
            self._ui(self._success, data)
        except MSCancelled:
            pass
        except MSAuthError as e:
            if not self.cancel.is_set():
                self._ui(self._fail, str(e))
        except Exception as e:
            if not self.cancel.is_set():
                self._ui(self._fail, f"Neočekivana greška: {e.__class__.__name__}")


class CrashDialog(ctk.CTkToplevel):
    """Kad se igra sruši: šta se desilo, zašto, dugme koje to popravi, kopiraj log, pokreni opet."""

    W, H = 560, 520
    DRIVER_URLS = (("nvoglv", "https://www.nvidia.com/Download/index.aspx"),
                   ("atio6axx", "https://www.amd.com/en/support/download/drivers.html"),
                   ("amd", "https://www.amd.com/en/support/download/drivers.html"),
                   ("ig", "https://www.intel.com/content/www/us/en/support/detect.html"))

    def __init__(self, app, info, inst=None):
        super().__init__(app)
        self.app, self.info, self.inst = app, info, inst
        self.title("FELYX · Igra se srušila")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        app.update_idletasks()
        x = app.winfo_rootx() + (app.winfo_width() - self.W) // 2
        y = app.winfo_rooty() + (app.winfo_height() - self.H) // 2
        self.geometry(f"{self.W}x{self.H}+{max(0, x)}+{max(0, y)}")
        self.transient(app)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        try:
            style_window(self)
        except Exception:
            pass

        box = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=22, border_width=1, border_color=BORDER)
        box.pack(fill="both", expand=True, padx=16, pady=16)
        head = ctk.CTkFrame(box, fg_color="transparent")
        head.pack(fill="x", padx=24, pady=(22, 0))
        ctk.CTkFrame(head, fg_color=RED, width=12, height=12, corner_radius=6).pack(side="left", pady=4)
        ctk.CTkLabel(head, text="Igra se srušila", font=font(18, True), text_color=TEXT).pack(side="left", padx=10)
        rc = info.get("rc")
        if rc not in (0, None):
            ctk.CTkLabel(head, text=f"kod {rc}", font=font(11), text_color=MUTED).pack(side="right")

        cause = ctk.CTkFrame(box, fg_color=PANEL_2, corner_radius=16, border_width=1, border_color=BORDER)
        cause.pack(fill="x", padx=24, pady=(16, 0))
        ctk.CTkLabel(cause, text="ŠTA SE DESILO", font=font(10, True), text_color=ACCENT_LIGHT).pack(anchor="w", padx=16, pady=(14, 2))
        ctk.CTkLabel(cause, text=info["title"], font=font(16, True), text_color=TEXT, anchor="w",
                     justify="left", wraplength=470).pack(anchor="w", padx=16)
        ctk.CTkLabel(cause, text=info["why"], font=font(12), text_color=MUTED, anchor="w",
                     justify="left", wraplength=470).pack(anchor="w", padx=16, pady=(4, 14))

        ctk.CTkLabel(box, text="ZADNJE LINIJE LOGA", font=font(10, True), text_color=MUTED).pack(anchor="w", padx=26, pady=(14, 4))
        logbox = ctk.CTkTextbox(box, height=150, corner_radius=12, fg_color="#0a0a0c", border_width=1,
                                border_color=BORDER, text_color="#c9c9cf",
                                font=ctk.CTkFont(family="Consolas", size=11), wrap="none")
        logbox.pack(fill="both", expand=True, padx=24)
        lines = [l for l in (info.get("log") or "").splitlines() if l.strip()]
        key = [l for l in lines if re.search(r"(Exception|Error|Caused by|Description:|Suspected|FATAL|requires)", l)]
        shown = (key[:12] + ["…"] + lines[-14:]) if key else lines[-30:]
        logbox.insert("end", "\n".join(shown) if shown else "Log je prazan (igra je pukla prije nego što je išta zapisala).")
        logbox.configure(state="disabled")

        self.msg = ctk.CTkLabel(box, text="", font=font(11), text_color=ACCENT, height=16)
        self.msg.pack(anchor="w", padx=26, pady=(6, 0))
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(4, 20))
        fix_label = self._fix_label(info.get("fix"))
        if fix_label:
            self.fix_btn = accent_button(row, fix_label, self._apply_fix, height=38)
            self.fix_btn.pack(side="left")
        ghost_button(row, "Kopiraj log", self._copy, height=38, size=12).pack(side="left", padx=(8, 0))
        if info.get("file"):
            ghost_button(row, "Otvori log", self._open_log, height=38, size=12).pack(side="left", padx=(8, 0))
        if inst:
            emerald_button(row, "Pokreni opet", self._relaunch, height=38).pack(side="right")
        else:
            ghost_button(row, "Zatvori", self.close, height=38, size=12).pack(side="right")
        try:
            window_fade(self, True)
        except Exception:
            pass
        self.after(50, self.lift)

    def _fix_label(self, fix):
        c = self.app.cfg
        if fix == "ram_up":
            return f"Daj više RAM-a ({min(max_ram_gb(), int(c.get('ram_gb', 4)) + 2)} GB)"
        if fix == "ram_down":
            return f"Smanji RAM ({max(2, int(c.get('ram_gb', 4)) - 2)} GB)"
        if fix == "java_auto":
            return "Vrati automatsku Javu" if c.get("java_path") else None
        if fix == "jvm_reset":
            return "Obriši JVM argumente" if c.get("jvm_args") else None
        if fix == "mods":
            return "Otvori folder modova"
        if fix == "driver":
            return "Skini novi drajver"
        if fix == "worlds":
            return "Otvori folder svjetova"
        return None

    def _apply_fix(self):
        c, fix = self.app.cfg, self.info.get("fix")
        try:
            if fix == "ram_up":
                c["ram_gb"] = min(max_ram_gb(), int(c.get("ram_gb", 4)) + 2)
                self.msg.configure(text=f"RAM je sad {c['ram_gb']} GB ✓  Pokreni opet.")
            elif fix == "ram_down":
                c["ram_gb"] = max(2, int(c.get("ram_gb", 4)) - 2)
                self.msg.configure(text=f"RAM je sad {c['ram_gb']} GB ✓  Pokreni opet.")
            elif fix == "java_auto":
                c["java_path"] = ""
                self.msg.configure(text="Launcher će sam skinuti pravu Javu ✓  Pokreni opet.")
            elif fix == "jvm_reset":
                c["jvm_args"] = ""
                self.msg.configure(text="JVM argumenti obrisani ✓  Pokreni opet.")
            elif fix == "mods":
                open_folder(Path(self.info["game_dir"]) / "mods")
                self.msg.configure(text="Izbaci mod koji smeta (ili ga ažuriraj u tabu Modovi).")
                return
            elif fix == "driver":
                low = (self.info.get("log") or "").lower()
                url = next((u for k, u in self.DRIVER_URLS if k in low), self.DRIVER_URLS[0][1])
                webbrowser.open(url)
                return
            elif fix == "worlds":
                WORLDS_DIR.mkdir(parents=True, exist_ok=True)
                open_folder(WORLDS_DIR)
                self.msg.configure(text="Napravi kopiju svijeta, pa probaj bez modova.")
                return
            self.app.save()
            try:
                self.app.pages["settings"].refresh()
            except Exception:
                pass
            self.fix_btn.configure(state="disabled")
        except Exception as e:
            self.msg.configure(text=f"Nije uspjelo: {e}", text_color=RED)

    def _copy(self):
        txt = (self.info.get("log") or "")[-60000:]
        head = f"FELYX {APP_VERSION} · {self.info['title']}\n"
        try:
            self.clipboard_clear()
            self.clipboard_append(head + txt)
            self.msg.configure(text="Log kopiran ✓  Zalijepi ga na Discord (Ctrl+V).", text_color=ACCENT)
        except Exception:
            pass

    def _open_log(self):
        try:
            open_file(self.info["file"])
        except Exception as e:
            self.msg.configure(text=f"Ne mogu otvoriti log ({e})", text_color=RED)

    def _relaunch(self):
        inst = self.inst
        self.close()
        self.app.after(200, lambda: self.app.launch(inst))

    def close(self):
        def gone():
            try:
                self.destroy()
            except Exception:
                pass
        try:
            window_fade(self, False, dur=0.16, dy=10, then=gone)
        except Exception:
            gone()


# ---------- Početna ----------
class _CanvasText:
    """Tekst nacrtan na canvasu preko slike (providna pozadina, blaga sjenka). Ima configure(text=…) kao label."""

    def __init__(self, cv, text, fnt, color):
        self.cv = cv
        # čist bijeli tekst, bez crne sjenke/obruba
        self.it = cv.create_text(0, 0, text=text, font=fnt, fill=color, anchor="sw", tags=("herotext",))

    def place(self, x, y):
        self.cv.coords(self.it, x, y)

    def configure(self, text=None, **_kw):
        if text is not None:
            self.cv.itemconfigure(self.it, text=text)

    config = configure

    def cget(self, key):
        return self.cv.itemcget(self.it, key)


class _CanvasPill:
    """Zaobljeno dugme nacrtano na canvasu preko slike. Uglovi i staklo su prava slika iza,
    pa nema pravougaonika ni mutne trake oko dugmadi. API kao CTkButton (configure/cget)."""

    def __init__(self, page, text, command, w, h, fg, hover, text_color, size=14, alpha=255,
                 border=None, values=None, on_select=None):
        self.page, self.cv = page, page.hero_cv
        self.command, self.w, self.h = command, w, h
        self.fg, self.hover_col, self.text_color = fg, hover, text_color
        self.size, self.alpha, self.border = size, alpha, border
        self.values, self.on_select = values, on_select
        self.state, self._text, self._hover = "normal", text, False
        self._anim_lock = False
        self.x = self.y = 0
        self._bg = None
        self._shape_cache = {}
        self.img_id = self.cv.create_image(0, 0, anchor="nw", tags=("herobtn",))
        self.txt_id = self.cv.create_text(0, 0, text=self._label(), fill=text_color, anchor="center",
                                          font=self._font(), tags=("herobtn",))
        for i in (self.img_id, self.txt_id):
            self.cv.tag_bind(i, "<Enter>", self._enter)
            self.cv.tag_bind(i, "<Leave>", self._leave)
            self.cv.tag_bind(i, "<ButtonRelease-1>", self._click)

    def _s(self):
        return self.page._scale()

    def _font(self):
        return ("Segoe UI", -int(self.size * self._s()), "bold")

    def _label(self):
        return f"{self._text}    ▾" if self.values is not None else self._text

    # --- izgled ---
    def set_bg(self, shown):
        """shown = slika kako je trenutno na canvasu; isječe se komad iza dugmeta."""
        self._bg = shown
        self.render()

    def place(self, x, y):
        self.x, self.y = int(x), int(y)
        self.cv.coords(self.img_id, self.x, self.y)
        s = self._s()
        self.cv.coords(self.txt_id, self.x + self.w * s / 2, self.y + self.h * s / 2)
        self.render()

    def _shape(self, W, H, fill, alpha):
        key = (W, H, fill, alpha)
        im = self._shape_cache.get(key)
        if im is None:
            from PIL import ImageDraw
            k = 3
            big = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
            d = ImageDraw.Draw(big)
            r = H * k // 2
            if self.border:
                d.rounded_rectangle((0, 0, W * k - 1, H * k - 1), radius=r, fill=_rgb(self.border) + (min(255, alpha + 60),))
                d.rounded_rectangle((k, k, W * k - 1 - k, H * k - 1 - k), radius=r - k, fill=_rgb(fill) + (alpha,))
            else:
                d.rounded_rectangle((0, 0, W * k - 1, H * k - 1), radius=r, fill=_rgb(fill) + (alpha,))
            im = big.resize((W, H), getattr(Image, "Resampling", Image).LANCZOS)
            if len(self._shape_cache) > 64:
                self._shape_cache.clear()
            self._shape_cache[key] = im
        return im

    def render(self):
        from PIL import ImageTk
        s = self._s()
        W, H = max(2, int(self.w * s)), max(2, int(self.h * s))
        fill = self.hover_col if (self._hover and self.state == "normal" and not self._anim_lock) else self.fg
        pill = self._shape(W, H, fill, self.alpha)
        if self._bg is not None:
            bg = self._bg.convert("RGBA").crop((self.x, self.y, self.x + W, self.y + H))
            if bg.size != (W, H):
                bg = bg.resize((W, H))
        else:
            bg = Image.new("RGBA", (W, H), _rgb(PANEL) + (255,))
        out = Image.alpha_composite(bg, pill).convert("RGB")
        self._photo = ImageTk.PhotoImage(out)
        self.cv.itemconfigure(self.img_id, image=self._photo)
        col = self.text_color if self.state == "normal" else MUTED
        self.cv.itemconfigure(self.txt_id, text=self._label(), fill=col, font=self._font())
        self.cv.tag_raise(self.img_id)
        self.cv.tag_raise(self.txt_id)

    # --- miš ---
    def _enter(self, _e=None):
        self._hover = True
        self.cv.configure(cursor="hand2" if self.state == "normal" else "")
        self.render()

    def _leave(self, _e=None):
        self._hover = False
        self.cv.configure(cursor="")
        self.render()

    def _click(self, _e=None):
        if self.state != "normal":
            return
        if self.values is not None:
            self._popup()
        elif self.command:
            self.command()

    def _popup(self):
        import tkinter as _tk
        m = _tk.Menu(self.cv, tearoff=0, bg=PANEL, fg=TEXT, activebackground=ACCENT_DARK,
                     activeforeground=TEXT, bd=0, relief="flat", font=("Segoe UI", -int(13 * self._s())))
        for v in self.values:
            m.add_command(label=v, command=lambda v=v: self._pick(v))
        try:
            m.tk_popup(self.winfo_rootx(), self.winfo_rooty() + self.winfo_height() + 4)
        finally:
            m.grab_release()

    def _pick(self, v):
        self.set(v)
        if self.on_select:
            self.on_select(v)

    # --- API kao CTk ---
    def configure(self, text=None, fg_color=None, text_color=None, state=None, values=None, **_kw):
        if text is not None:
            self._text = text
        if fg_color is not None:
            self.fg = fg_color
        if text_color is not None:
            self.text_color = text_color
        if state is not None:
            self.state = state
        if values is not None:
            self.values = list(values)
        self.render()

    config = configure

    def cget(self, key):
        return {"text": self._text, "fg_color": self.fg, "text_color": self.text_color, "state": self.state}.get(key)

    def set(self, v):
        self._text = v
        self.render()

    def get(self):
        return self._text

    def update_idletasks(self):
        self.cv.update_idletasks()

    def winfo_exists(self):
        return self.cv.winfo_exists()

    def winfo_rootx(self):
        return self.cv.winfo_rootx() + self.x

    def winfo_rooty(self):
        return self.cv.winfo_rooty() + self.y

    def winfo_width(self):
        return int(self.w * self._s())

    def winfo_height(self):
        return int(self.h * self._s())


class HomePage(ctk.CTkFrame):
    """Početna u bento rasporedu: velika Igraj pločica, Novosti, Zadnje igrano, RAM i Popularni modovi."""

    def __init__(self, master, app: Launcher):
        super().__init__(master, fg_color=BG, corner_radius=0)
        self.app = app
        self.hero_path = None
        self.hero_url = None
        self._resize_job = None
        self._picker = None
        self.mods_key = None
        self._counts, self._count_jobs = {}, {}
        self.grid_columnconfigure(0, weight=3, uniform="b")
        self.grid_columnconfigure(1, weight=3, uniform="b")
        self.grid_columnconfigure(2, weight=3, uniform="b", minsize=280)
        self.grid_rowconfigure(0, weight=1)

        # ----- Velika pločica (2x): slika preko cijele pločice + Igraj -----
        hero = card(self, radius=24)
        hero.grid(row=0, column=0, columnspan=2, sticky="nsew", padx=(12, 7), pady=(16, 7))
        self.holder = hero
        import tkinter as _tk
        self.hero_cv = _tk.Canvas(hero, bg=PANEL, highlightthickness=0, bd=0, width=10, height=10)
        _s = self._scale()
        self.hero_cv.place(x=int(6 * _s), y=int(6 * _s))
        self._cv_img = self.hero_cv.create_image(0, 0, anchor="nw")
        self.hero_cv.bind("<Button-3>", self._hero_menu)
        self.hero_tag = ctk.CTkLabel(hero, text="  MINECRAFT  ", font=font(11, True), text_color=ON_ACCENT,
                                     fg_color=ACCENT, corner_radius=12, height=26)
        self.hero_tag.place(x=24, y=24)

        _s = self._scale()
        self.title_lbl = _CanvasText(self.hero_cv, "Spreman za igru?", ("Segoe UI", -int(36 * _s), "bold"), TEXT)
        self.sub = _CanvasText(self.hero_cv, "", ("Segoe UI", -int(14 * _s)), "#ffffff")
        # dugmad su nacrtana direktno na slici: slika ide ispod njih, bez traka i mutnih pravougaonika
        self.ROW_H = 50
        self.play_btn = _CanvasPill(self, "▶   Igraj", self._play, 180, 50, EMERALD, EMERALD_HOVER, ON_EMERALD, size=19)
        glass = dict(fg=PANEL_2, hover=BORDER, text_color=TEXT, size=14, alpha=175, border=BORDER)
        self.pick_btn = _CanvasPill(self, "Učitavam verzije…", self._open_picker, 170, 50, **glass)
        self.loader_menu = _CanvasPill(self, "Vanilla", None, 140, 50, values=[n for _, n in LOADERS],
                                       on_select=self._set_loader, **glass)
        self.folder_btn = _CanvasPill(self, "📁", self._open_game_folder, 50, 50, **dict(glass, size=18))
        hero.bind("<Configure>", self._on_resize)
        self._hero_btns = [self.play_btn, self.pick_btn, self.loader_menu, self.folder_btn]

        # ----- Visoka pločica desno: Novosti -----
        self.news = card(self, radius=24)
        self.news.grid(row=0, column=2, rowspan=2, sticky="nsew", padx=(7, 24), pady=(16, 7))
        self._build_news()

        # ----- Male pločice: Zadnje igrano + RAM -----
        self.play_tile = card(self, radius=24, height=150)
        self.play_tile.grid(row=1, column=0, sticky="nsew", padx=(12, 7), pady=7)
        self.play_tile.grid_propagate(False)
        self.play_tile.pack_propagate(False)
        ctk.CTkLabel(self.play_tile, text="ZADNJE IGRANO", font=font(11, True),
                     text_color=ACCENT_LIGHT).place(x=20, y=16)
        self.last_val = ctk.CTkLabel(self.play_tile, text="Još nisi igrao", font=font(22, True), text_color=TEXT)
        self.last_val.place(x=20, y=40)
        self.last_sub = ctk.CTkLabel(self.play_tile, text="", font=font(12), text_color=MUTED, justify="left")
        self.last_sub.place(x=20, y=74)
        self.bars = ctk.CTkCanvas(self.play_tile, width=10, height=int(84 * self._scale()), bg=PANEL, highlightthickness=0)
        self.bars.place(relx=1.0, x=-18, rely=1.0, y=-14, anchor="se", relwidth=0.46)
        self.bars.bind("<Configure>", lambda e: self._draw_bars())

        self.ram_tile = card(self, radius=24, height=150)
        self.ram_tile.grid(row=1, column=1, sticky="nsew", padx=7, pady=7)
        self.ram_tile.grid_propagate(False)
        ctk.CTkLabel(self.ram_tile, text="RAM", font=font(11, True), text_color=ACCENT_LIGHT).place(x=20, y=16)
        self.ram_val = ctk.CTkLabel(self.ram_tile, text="", font=font(22, True), text_color=TEXT)
        self.ram_val.place(x=20, y=40)
        self.ram_sub = ctk.CTkLabel(self.ram_tile, text="", font=font(12), text_color=MUTED, justify="left")
        self.ram_sub.place(x=20, y=74)
        self.ring = ctk.CTkCanvas(self.ram_tile, width=10, height=10, bg=PANEL, highlightthickness=0, cursor="hand2")
        self.ring.place(relx=1.0, x=-20, rely=0.5, anchor="e")
        self.ring.configure(width=int(92 * self._scale()), height=int(92 * self._scale()))
        for w in (self.ram_tile, self.ram_val, self.ram_sub, self.ring):
            w.bind("<Button-1>", lambda e: self.app.show("settings"))

        # ----- Široka pločica dole: Popularni modovi -----
        mods = card(self, radius=24)
        mods.grid(row=2, column=0, columnspan=3, sticky="ew", padx=(12, 24), pady=(7, 20))
        mhead = ctk.CTkFrame(mods, fg_color="transparent")
        mhead.pack(fill="x", padx=18, pady=(14, 8))
        ctk.CTkLabel(mhead, text="POPULARNI MODOVI", font=font(11, True), text_color=ACCENT_LIGHT).pack(side="left")
        self.mods_hint = ctk.CTkLabel(mhead, text="", font=font(12), text_color=MUTED)
        self.mods_hint.pack(side="left", padx=10)
        ctk.CTkButton(mhead, text="Svi modovi  →", width=10, height=26, fg_color="transparent",
                      hover_color=PANEL_2, text_color=ACCENT_LIGHT, font=font(12, True), corner_radius=13,
                      command=lambda: self.app.show("mods")).pack(side="right")
        self.mod_row = ctk.CTkFrame(mods, fg_color="transparent", height=78)
        self.mod_row.pack(fill="x", padx=12, pady=(0, 14))
        for c in range(4):
            self.mod_row.grid_columnconfigure(c, weight=1, uniform="m")
        self._mods_message("Učitavam modove…")
        self._update_stats()

    # ----- Statistika (Zadnje igrano + RAM) -----
    def _scale(self):
        try:
            return self._get_widget_scaling()
        except Exception:
            return 1.0

    def _update_stats(self):
        cfg = self.app.cfg
        last = cfg.get("last_session") or {}
        ts = last.get("ts") or (cfg.get("last_vanilla") or {}).get("ts")
        if ts:
            self.last_val.configure(text=ago(ts))
            ver = last.get("version") or (cfg.get("last_vanilla") or {}).get("version", "")
            dur = last.get("seconds")
            bits = [last.get("label") or (f"Minecraft {ver}" if ver else "")]
            if dur:
                bits.append(fmt_duration(dur))
            self.last_sub.configure(text=" · ".join(b for b in bits if b))
        else:
            self.last_val.configure(text="Još nisi igrao")
            self.last_sub.configure(text="Pritisni Igraj i kreni")
        total = sum((cfg.get("playtime_days") or {}).values())
        if total:
            base = self.last_sub.cget("text")
            self._count("playtime", total, lambda v: self.last_sub.configure(
                text=base + f"\nUkupno {fmt_duration(v)}"))
        self._draw_bars()

        ram = int(cfg.get("ram_gb", 4))
        tot = total_ram_gb() or 0
        self.ram_sub.configure(text=f"preporučeno {recommended_ram_gb()} GB\nklikni za promjenu")

        def draw_ram(v):
            self.ram_val.configure(text=f"{int(round(v))} GB" + (f" / {tot} GB" if tot else ""))
            self._draw_ring(v / tot if tot else 0.5)
        self._count("ram", ram, draw_ram)

    def _count(self, key, target, draw, dur=0.9):
        """Broj se glatko "odbroji" od stare do nove vrednosti."""
        prev = self._counts.get(key, 0)
        self._counts[key] = target
        job = self._count_jobs.pop(key, None)
        if job:
            try:
                self.after_cancel(job)
            except Exception:
                pass
        if prev == target:
            draw(target)
            return
        t0 = time.perf_counter()

        def tick():
            self._count_jobs.pop(key, None)
            k = _ease_out(min(1.0, (time.perf_counter() - t0) / dur))
            try:
                draw(prev + (target - prev) * k)
            except Exception:
                return
            if k < 1.0:
                self._count_jobs[key] = self.after(16, tick)
        tick()

    def _draw_bars(self):
        c = self.bars
        s = self._scale()
        w, h = c.winfo_width(), c.winfo_height()
        if w < 10 or h < 10:
            return
        c.delete("all")
        days = self.app.cfg.get("playtime_days") or {}
        today = time.localtime()
        vals = []
        for i in range(6, -1, -1):
            d = time.strftime("%Y-%m-%d", time.localtime(time.mktime(today) - i * 86400))
            vals.append(days.get(d, 0))
        names = ["P", "U", "S", "Č", "P", "S", "N"]   # pon..ned
        labels = [names[time.localtime(time.mktime(today) - i * 86400).tm_wday] for i in range(6, -1, -1)]
        top = max(vals) or 1
        gap = 8 * s
        bw = (w - gap * 6) / 7
        lab_h = 18 * s
        val_h = 14 * s
        fs = max(7, int(9 * s))
        # najduži dan u sedmici dobije mali natpis iznad stubića
        best = max(range(7), key=lambda j: vals[j]) if any(vals) else -1
        h_full = h
        h = h_full - lab_h
        for i, lab in enumerate(labels):
            cx = i * (bw + gap) + bw / 2
            c.create_text(cx, h_full - lab_h / 2 + 1, text=lab, fill=EMERALD if i == 6 else MUTED,
                          font=("Segoe UI", fs, "bold"))
        for i, v in enumerate(vals):
            x0 = i * (bw + gap)
            bh = max(4 * s, (h - val_h - 2) * v / top)
            color = EMERALD if i == 6 else ("#5b5b63" if v else BORDER)
            if i == best and v:
                c.create_text(x0 + bw / 2, h - bh - val_h / 2 - 1, text=fmt_duration(v),
                              fill=TEXT if i != 6 else EMERALD, font=("Segoe UI", fs, "bold"))
            r = min(bw / 2, 4 * s)
            y0 = h - bh
            c.create_rectangle(x0, y0 + r, x0 + bw, h, fill=color, outline="")
            c.create_oval(x0, y0, x0 + 2 * r, y0 + 2 * r, fill=color, outline="")
            c.create_oval(x0 + bw - 2 * r, y0, x0 + bw, y0 + 2 * r, fill=color, outline="")
            c.create_rectangle(x0 + r, y0, x0 + bw - r, y0 + r, fill=color, outline="")

    def _draw_ring(self, frac):
        c = self.ring
        s = self._scale()
        size = 92 * s
        th = 9 * s
        c.delete("all")
        pad = th / 2 + 2
        box = (pad, pad, size - pad, size - pad)
        c.create_oval(*box, outline=BORDER, width=th)
        frac = max(0.02, min(1.0, frac))
        c.create_arc(*box, start=90, extent=-360 * frac + 0.01, style="arc", outline=EMERALD, width=th)
        c.create_text(size / 2, size / 2, text=f"{int(round(frac * 100))}%", fill=TEXT,
                      font=("Segoe UI", int(13 * s), "bold"))

    # ----- Novosti -----
    def _build_news(self):
        for w in self.news.winfo_children():
            w.destroy()
        nhead = ctk.CTkFrame(self.news, fg_color="transparent")
        nhead.pack(fill="x", padx=(20, 12), pady=(16, 8))
        ctk.CTkLabel(nhead, text="NOVOSTI", font=font(11, True), text_color=ACCENT_LIGHT).pack(side="left")
        ctk.CTkButton(nhead, text="Sve  →", width=10, height=24, fg_color="transparent", hover_color=PANEL_2,
                      text_color=MUTED, font=font(11, True), corner_radius=12,
                      command=lambda: webbrowser.open("https://www.minecraft.net/en-us/articles")).pack(side="right")
        self._build_overview()
        items = self.app.media.news[:5]
        if not items:
            for title, body in NEWS:
                box = ctk.CTkFrame(self.news, fg_color=PANEL_2, corner_radius=14, border_width=1, border_color=BORDER)
                box.pack(fill="x", padx=12, pady=(0, 10))
                ctk.CTkLabel(box, text=title, font=font(14, True), text_color=TEXT,
                             wraplength=220, justify="left").pack(anchor="w", padx=14, pady=(12, 0))
                ctk.CTkLabel(box, text=body, font=font(12), text_color=MUTED,
                             wraplength=220, justify="left").pack(anchor="w", padx=14, pady=(2, 12))
            return
        for n in items:
            row = ctk.CTkFrame(self.news, fg_color=PANEL_2, corner_radius=14, border_width=1, border_color=BORDER,
                               cursor="hand2")
            row.pack(fill="x", padx=12, pady=(0, 10))
            thumb = ctk.CTkLabel(row, text="", width=88, height=58, fg_color=BORDER, corner_radius=10)
            thumb.pack(side="left", padx=8, pady=8)
            txt = ctk.CTkFrame(row, fg_color="transparent")
            txt.pack(side="left", fill="x", expand=True, padx=(4, 8))
            t = ctk.CTkLabel(txt, text=n.get("title", ""), font=font(12, True), text_color=TEXT,
                             wraplength=140, justify="left", anchor="w")
            t.pack(anchor="w")
            d = ctk.CTkLabel(txt, text=n.get("date", ""), font=font(11), text_color=MUTED)
            d.pack(anchor="w")
            img = (n.get("playPageImage") or n.get("newsPageImage") or {}).get("url")
            self.app.with_image(img, 88, 58, lambda im, l=thumb: set_icon(l, im), rounded=10, bg=PANEL_2)
            link = n.get("readMoreLink")
            if link:
                for w in (row, thumb, txt, t, d):
                    w.bind("<Button-1>", lambda e, u=link: webbrowser.open(u))

    def _build_overview(self):
        """Blok na dnu Novosti: najnovije verzije i tvoja statistika (prave vrijednosti)."""
        box = ctk.CTkFrame(self.news, fg_color=PANEL_2, corner_radius=16, border_width=1, border_color=BORDER)
        box.pack(side="bottom", fill="x", padx=12, pady=(4, 12))
        ctk.CTkLabel(box, text="PREGLED", font=font(11, True), text_color=ACCENT_LIGHT).pack(anchor="w", padx=16, pady=(12, 6))
        cfg = self.app.cfg
        lat = self.app.media.latest or {}
        total = sum((cfg.get("playtime_days") or {}).values())
        rows = [
            ("Najnovija verzija", lat.get("release") or "—", True),
            ("Snapshot", lat.get("snapshot") or "—", False),
            ("Modpackova", str(len(cfg.get("modpacks") or {})), False),
            ("Ukupno igrano", fmt_duration(total) if total else "0m", False),
        ]
        for i, (k, v, hot) in enumerate(rows):
            r = ctk.CTkFrame(box, fg_color="transparent", height=26)
            r.pack(fill="x", padx=16, pady=(0, 12 if i == len(rows) - 1 else 2))
            ctk.CTkLabel(r, text=k, font=font(12), text_color=MUTED, height=22).pack(side="left")
            if hot:
                ctk.CTkLabel(r, text=f" {v} ", font=font(11, True), text_color=ON_EMERALD, fg_color=EMERALD,
                             corner_radius=10, height=22).pack(side="right")
            else:
                ctk.CTkLabel(r, text=v, font=font(12, True), text_color=TEXT, height=22).pack(side="right")

    def media_ready(self):
        self._build_news()
        self._update_sub()
        self._update_hero()
        self._load_mods()

    # ----- Hero slika -----
    def _hero_key_name(self, inst):
        if not inst:
            return ""
        return ("pack:" + str(inst["modpack"])) if inst.get("modpack") else ("ver:" + str(inst["version"]))

    def _update_hero(self, force=False):
        inst = self.selected()
        key = self._hero_key_name(inst)
        custom = (self.app.cfg.get("hero_custom") or {}).get(key)
        if custom and os.path.exists(custom):
            url = "file:" + custom
        else:
            url = self.app.media.version_image(inst["version"] if inst else "", wide=True)
        tag = key + "|" + (url or "")
        if not url or (tag == self.hero_url and not force):
            return
        self.hero_url = tag
        pack = inst.get("modpack") if inst and not url.startswith("file:") else None

        def worker():
            try:
                if url.startswith("file:"):
                    path = Path(url[5:])
                else:
                    path = None
                    if pack:
                        # modpack: prava HD slika iz Modrinth galerije (obično 1920px+) umjesto male 540px
                        hd = modpack_banner(pack)
                        if hd:
                            try:
                                path = fetch_image(hd)
                            except Exception:
                                path = None
                    if path is None and inst and not pack and not era_art(inst["version"]):
                        # nova verzija (26.x…): HD slika iz članka umjesto mutne 540px
                        hd = article_hero(inst["version"])
                        if hd:
                            try:
                                path = fetch_image(hd)
                            except Exception:
                                path = None
                    if path is None:
                        path = fetch_image(url)
            except Exception:
                return
            self.app.ui(self._set_hero, path, tag)

        threading.Thread(target=worker, daemon=True).start()

    def _hero_menu(self, event):
        import tkinter as _tk
        m = _tk.Menu(self, tearoff=0, bg=PANEL_2, fg=TEXT, activebackground=EMERALD, activeforeground=ON_EMERALD, bd=0)
        m.add_command(label="Izaberi svoju pozadinu (4K)…", command=self._pick_hero_bg)
        key = self._hero_key_name(self.selected())
        if (self.app.cfg.get("hero_custom") or {}).get(key):
            m.add_command(label="Vrati originalnu sliku", command=self._reset_hero_bg)
        try:
            m.tk_popup(event.x_root, event.y_root)
        finally:
            m.grab_release()

    def _pick_hero_bg(self):
        from tkinter import filedialog
        p = filedialog.askopenfilename(title="Izaberi pozadinu",
                                       filetypes=[("Slike", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Svi fajlovi", "*.*")])
        if not p:
            return
        key = self._hero_key_name(self.selected())
        if not key:
            return
        try:
            dst = CACHE / "img" / ("custom_" + hashlib.sha1(key.encode()).hexdigest() + os.path.splitext(p)[1].lower())
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst)
        except Exception:
            return
        self.app.cfg.setdefault("hero_custom", {})[key] = str(dst)
        save_config(self.app.cfg)
        self._update_hero(force=True)

    def _reset_hero_bg(self):
        key = self._hero_key_name(self.selected())
        (self.app.cfg.get("hero_custom") or {}).pop(key, None)
        save_config(self.app.cfg)
        self._update_hero(force=True)

    def _set_hero(self, path, url):
        if url != self.hero_url:
            return
        self.hero_path = path
        self._draw_hero()
        threading.Thread(target=make_splash_bg, args=(path,), daemon=True).start()

    def _layout_hero_text(self):
        """Naslov i opis stoje iznad reda sa dugmadima, nacrtani preko slike."""
        try:
            s = self._scale()
            hw, hh = self.holder.winfo_width(), self.holder.winfo_height()
            cw, ch = max(10, hw - int(12 * s)), max(10, hh - int(12 * s))
            if not getattr(self, "_hero_photo", None):
                self.hero_cv.configure(width=cw, height=ch)
            row_h = int(self.ROW_H * s)
            row_top = hh - int(24 * s) - row_h - int(6 * s)
            x = int(22 * s)
            self.sub.place(x, row_top - int(14 * s))
            self.title_lbl.place(x, row_top - int(14 * s) - int(22 * s))
            bx = x
            for i, b_ in enumerate(self._hero_btns):
                b_.place(bx, row_top)
                bx += b_.winfo_width() + int(10 * s)
        except Exception:
            pass

    def _set_cv_image(self, pil):
        from PIL import ImageTk
        self._hero_photo = ImageTk.PhotoImage(pil)
        self.hero_cv.configure(width=pil.width, height=pil.height)
        self.hero_cv.itemconfigure(self._cv_img, image=self._hero_photo)
        self.hero_cv.tag_raise("herotext")
        for b_ in getattr(self, "_hero_btns", []):
            b_.set_bg(pil)

    def _match_row_bg(self, im, w, h):
        return
        try:
            s = self._scale()
            sx, sy = im.width / w, im.height / h
            rw = max(20, int(self.ctrl.winfo_width() / s))
            rh = max(10, int(self.ctrl.winfo_height() / s))
            x0, y1 = 28 - 6, h + 6 - 24 - 6
            box = (int(x0 * sx), int((y1 - rh) * sy), int((x0 + rw) * sx), int(y1 * sy))
            r, g, b = im.convert("RGB").crop(box).resize((1, 1), Image.LANCZOS).getpixel((0, 0))
            col = f"#{r:02x}{g:02x}{b:02x}"
            self.ctrl.configure(fg_color=col)
            for b_ in self._hero_btns:
                b_.configure(bg_color=col)
        except Exception:
            pass

    def _on_resize(self, _e=None):
        self._layout_hero_text()
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(120, self._draw_hero)

    def _draw_hero(self):
        self._resize_job = None
        if not self.hero_path:
            return
        scale = self._scale()
        w = int(self.holder.winfo_width() / scale) - 12
        h = int(self.holder.winfo_height() / scale) - 12
        if w < 40 or h < 40:
            return
        ctrl_h = self.ROW_H + 24
        key = ("hero", str(self.hero_path), w, h, ctrl_h)
        if getattr(self, "_hero_key", None) == key:
            return
        prev_key = getattr(self, "_hero_key", None)
        self._hero_key = key
        old = getattr(self, "_hero_pil", None)
        changed_pic = prev_key is not None and prev_key[1] != key[1]
        path = self.hero_path
        px = (max(1, int(w * scale)), max(1, int(h * scale)))   # tačna veličina na ekranu

        def worker():
            # sve teško (PIL) ide ovdje, van glavne niti -> prozor se ne zamrzne
            try:
                im = hero_image(path, w, h, ctrl_h)
                shown = im.resize(px, getattr(Image, "Resampling", Image).LANCZOS)
                from PIL import ImageFilter as _IF
                shown = shown.filter(_IF.UnsharpMask(radius=1.2, percent=60, threshold=2))
                frames = []
                if changed_pic and old is not None and old.size == im.size and old.mode == im.mode:
                    sw, sh = max(1, px[0] // 2), max(1, px[1] // 2)
                    o2, n2 = old.resize((sw, sh)), im.resize((sw, sh))
                    for i in range(1, 9):
                        frames.append(Image.blend(o2, n2, _ease_in_out(i / 9)).resize(px))
            except Exception:
                return
            self.app.ui(self._hero_ready, key, im, shown, frames, w, h)

        threading.Thread(target=worker, daemon=True).start()

    def _hero_ready(self, key, im, shown, frames, w, h):
        if getattr(self, "_hero_key", None) != key:
            return
        self._hero_pil = im
        if frames:
            self._hero_fade(frames, shown, w, h)    # nova slika se pretopi preko stare
        else:
            self._hero_token = None
            self._set_cv_image(shown)
        self._match_tag_bg(im, w, h)
        self._match_row_bg(im, w, h)
        self._layout_hero_text()
        self.hero_tag.lift()

    def _match_tag_bg(self, im, w, h):
        """Uglovi oznake (npr. VANILLA 26.3) dobiju boju slike iza sebe, da nema crnih ćoškova."""
        try:
            sx, sy = im.width / w, im.height / h
            tw = max(20, int(self.hero_tag.winfo_width() / self._scale()))
            th = max(10, int(self.hero_tag.winfo_height() / self._scale()))
            x0, y0 = 18, 18          # oznaka je na (24, 24), slika na (6, 6)
            box = (int(x0 * sx), int(y0 * sy), int((x0 + tw) * sx), int((y0 + th) * sy))
            r, g, b = im.convert("RGB").crop(box).resize((1, 1), Image.LANCZOS).getpixel((0, 0))
            self.hero_tag.configure(bg_color=f"#{r:02x}{g:02x}{b:02x}")
        except Exception:
            pass

    def _hero_fade(self, frames, new, w, h, dur=0.35):
        """Međukoraci su već izračunati u pozadini, ovdje se samo prikazuju."""
        token = object()
        self._hero_token = token
        seq = list(frames) + [new]
        t0 = time.perf_counter()

        def tick():
            if getattr(self, "_hero_token", None) is not token:
                return
            i = min(len(seq) - 1, int((time.perf_counter() - t0) / dur * len(seq)))
            fr = seq[i]
            try:
                self._set_cv_image(fr)
            except Exception:
                return
            if i < len(seq) - 1:
                self.after(max(16, int(dur * 1000 / len(seq))), tick)
        tick()

    # ----- izbor verzije -----
    def selected(self):
        """Verzija izabrana pored Igraj dugmeta, sa loaderom koji je izabran za nju."""
        pick = self.app.cfg.get("home_pick") or {}
        if pick.get("kind") == "modpack":
            rec = (self.app.cfg.get("modpacks") or {}).get(pick.get("id"))
            if rec:
                return modpack_instance(rec)
        vid = pick.get("id") if pick.get("kind") == "version" else None
        if not vid:
            vid = self.app.media.latest.get("release") or self.app.cfg.get("last_vanilla", {}).get("version")
        if not vid:
            return None
        return loader_instance(vid, get_loader(self.app.cfg, vid))

    def game_folder(self):
        inst = self.selected()
        return instance_dir(inst) if inst else GAME_DIR

    def _open_game_folder(self):
        path = self.game_folder()
        try:
            open_folder(path)
            self.app.set_status(f"Folder igre: {path}", ACCENT_LIGHT)
        except Exception as e:
            self.app.set_status(f"Ne mogu otvoriti folder ({e}): {path}", "#f87171")

    def _pick_label(self, inst):
        if not inst:
            return "Učitavam verzije…"
        if inst.get("modpack"):
            name = inst["name"] if len(inst["name"]) <= 14 else inst["name"][:13] + "…"
            return f"{name}   ▾"
        ok = "  ✓" if is_installed(inst["version"]) else ""
        return f"{inst['version']}{ok}   ▾"

    def _open_picker(self):
        if self._picker and self._picker.winfo_exists():
            self._picker.close()
            return
        self._picker = VersionPicker(self.app, self.pick_btn, self.selected(), self._on_pick)

    def _on_pick(self, kind, value):
        self.app.cfg["home_pick"] = {"kind": kind if kind in ("version", "modpack") else "version", "id": value}
        self.app.save()
        self._update_sub()
        self._update_hero()
        self._load_mods()

    def _set_loader(self, name):
        inst = self.selected()
        if not inst or inst.get("modpack"):
            return
        set_loader(self.app.cfg, inst["version"], LOADER_ID.get(name, "vanilla"))
        self.app.save()
        self._update_sub()
        self._load_mods()

    def _sync_loader_menu(self, inst):
        if not inst:
            return
        if inst.get("modpack"):
            # modpack ima svoj loader, ne mijenja se
            name = LOADER_NAME.get(inst["loader"], inst["loader"])
            self.loader_menu.configure(values=[name], state="disabled")
            self.loader_menu.set(name)
            return
        self.loader_menu.configure(values=[LOADER_NAME[lid] for lid in loaders_for(inst["version"])], state="normal")
        self.loader_menu.set(LOADER_NAME[inst["loader"]])

    def refresh(self):
        self._update_sub()
        self._update_stats()
        if self.app.media.ready:
            self._update_hero()
            self._load_mods()

    def _update_sub(self):
        inst = self.selected()
        self.pick_btn.configure(text=self._pick_label(inst))
        self._sync_loader_menu(inst)
        if not inst:
            self.sub.configure(text="")
            return
        who = f"igraš kao {self.app.player_name()}"
        vid = inst["version"]
        if inst.get("modpack"):
            name = inst["name"] if len(inst["name"]) <= 26 else inst["name"][:25] + "…"
            self.title_lbl.configure(text=name)
            self.hero_tag.configure(text=f"  MODPACK · {vid}  ")
            ln = LOADER_NAME.get(inst["loader"], inst["loader"])
            self.sub.configure(text=f"{ln} {vid} · {mod_count(inst)} modova · {who}")
            return
        self.title_lbl.configure(text=f"Minecraft {vid}")
        if inst["loader"] == "optifine":
            self.hero_tag.configure(text=f"  OPTIFINE {vid}  ")
            self.sub.configure(text=f"OptiFine · shaderi, zoom na C · {who}")
        elif inst["loader"] != "vanilla":
            name = LOADER_NAME[inst["loader"]]
            self.hero_tag.configure(text=f"  {name.upper()} {vid}  ")
            self.sub.configure(text=f"{name} · {mod_count(inst)} modova · {who}")
        else:
            self.hero_tag.configure(text=f"  VANILLA {vid}  ")
            state = "instalirana" if is_installed(vid) else "skida se kad pritisneš Igraj"
            self.sub.configure(text=f"Vanilla · {state} · {who}")

    def _play(self):
        self.app.launch(self.selected())

    # ----- Popularni modovi -----
    def _mods_message(self, text):
        for w in self.mod_row.winfo_children():
            w.destroy()
        if text == "Učitavam modove…":
            skeleton(self.mod_row, 4, 74, grid_cols=4)
            return
        ctk.CTkLabel(self.mod_row, text=text, font=font(12), text_color=MUTED, height=74).grid(row=0, column=0, columnspan=4)

    def _load_mods(self):
        inst = self.selected()
        if not inst:
            return
        vid = inst["version"]
        if inst.get("modpack"):
            ml = inst["loader"] if inst["loader"] in MOD_LOADERS else "fabric"
            key = (vid, ml, inst["modpack"])
            self._mods_inst = inst
            hint = f"za {inst['name'][:24]}"
        else:
            ml = mods_loader(self.app.cfg, vid)
            key = (vid, ml)
            self._mods_inst = loader_instance(vid, ml)
            hint = f"za {LOADER_NAME[ml]} {vid}"
        if self.mods_key == key:
            return
        self.mods_key = key
        self.mods_hint.configure(text=hint)
        self._mods_message("Učitavam modove…")

        def worker():
            try:
                hits = search_mods(vid, limit=4, loader=ml)
                self.app.ui(self._show_mods, hits, key)
            except Exception:
                self.app.ui(self._mods_message, "Ne mogu da učitam modove (provjeri internet).")
                self.mods_key = None

        threading.Thread(target=worker, daemon=True).start()

    def _show_mods(self, hits, key):
        if key != self.mods_key:
            return
        vid, ml = key[0], key[1]
        if not hits:
            self._mods_message(f"Nema {LOADER_NAME[ml]} modova za {vid}.")
            return
        for w in self.mod_row.winfo_children():
            w.destroy()
        inst = getattr(self, "_mods_inst", None) or loader_instance(vid, ml)
        have = installed_mod_ids(inst)
        for i, h in enumerate(hits[:4]):
            c = ctk.CTkFrame(self.mod_row, fg_color=PANEL_2, corner_radius=16, border_width=1, border_color=BORDER,
                             width=60, height=74)
            c.pack_propagate(False)      # širinu određuje kolona, ne sadržaj -> ništa ne izlazi van ekrana
            c.grid(row=0, column=i, sticky="ew", padx=6)
            float_in(c, delay=i * 70, dx=16, pad=(6, 6), manager="grid")
            ico = ctk.CTkLabel(c, text=h["title"][:1].upper(), width=46, height=46, fg_color=ACCENT_DARK,
                               corner_radius=12, text_color=ACCENT_LIGHT, font=font(18, True))
            ico.pack(side="left", padx=(12, 10), pady=14)
            if h.get("icon_url"):
                self.app.with_image(h["icon_url"], 46, 46, lambda im, l=ico: set_icon(l, im),
                                    rounded=12, bg=PANEL_2)
            # dugme se pakuje prije teksta da uvijek ostane vidljivo
            if h["project_id"] in have:
                ctk.CTkLabel(c, text="✓", font=font(15, True), text_color=EMERALD, width=30).pack(side="right", padx=12)
            else:
                b = accent_button(c, "Instaliraj", None, width=82, height=30, size=12, radius=15)
                b.configure(command=lambda p=h, btn=b: self._install(p, inst, btn))
                b.pack(side="right", padx=12)
            txt = ctk.CTkFrame(c, fg_color="transparent")
            txt.pack(side="left", fill="x", expand=True, pady=14)
            title = h["title"] if len(h["title"]) <= 15 else h["title"][:14].rstrip() + "…"
            ctk.CTkLabel(txt, text=title, font=font(13, True), text_color=TEXT, anchor="w", height=20).pack(anchor="w")
            ctk.CTkLabel(txt, text=f"{mod_category(h)} · {fmt_num(h['downloads'])}", font=font(11),
                         text_color=MUTED, anchor="w", height=16).pack(anchor="w")

    def _install(self, hit, inst, btn):
        btn.configure(text="…", state="disabled")

        def worker():
            try:
                install_mod(hit["project_id"], inst)
                self.app.ui(lambda: success_morph(btn, "✓", final_text_color=ACCENT_LIGHT))
                self.app.ui(self._mod_installed, hit["title"], inst)
            except Exception as e:
                self.app.ui(lambda: btn.configure(text="Greška", state="normal", fg_color=RED))
                self.app.ui(self.app.set_status, f"Greška: {e}", RED)

        threading.Thread(target=worker, daemon=True).start()

    def _mod_installed(self, title, inst):
        vid, lid = inst["version"], inst["loader"]
        if inst.get("modpack"):
            self._update_sub()
            self.app.set_status(f"{title} dodan u {inst['name']} ✓")
            return
        if get_loader(self.app.cfg, vid) != lid:
            set_loader(self.app.cfg, vid, lid)   # modovi rade samo sa svojim loaderom
            self.app.save()
        self._update_sub()
        self.app.set_status(f"{title} instaliran ✓  ({LOADER_NAME[lid]} {vid})")


class VersionPicker(ctk.CTkToplevel):
    """Padajuća lista pravih Minecraft verzija (sa Mojang servera) + tvoje instance."""
    PAGE = 80

    def __init__(self, app, anchor, current, on_pick):
        super().__init__(app)
        self.app, self.on_pick, self.current = app, on_pick, current
        self.filter = "packs" if (current or {}).get("modpack") else "release"
        self.shown = self.PAGE
        self.overrideredirect(True)
        self.configure(fg_color=BORDER)
        w, h = 500, 470
        anchor.update_idletasks()
        x = anchor.winfo_rootx()
        y = anchor.winfo_rooty() - h - 6
        if y < 0:
            y = anchor.winfo_rooty() + anchor.winfo_height() + 6
        self.geometry(f"{w}x{h}+{x}+{y}")

        box = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=0)
        box.pack(fill="both", expand=True, padx=1, pady=1)

        self.search = ctk.CTkEntry(box, placeholder_text="Traži verziju, npr. 1.20.1", height=36, corner_radius=R,
                                   fg_color=PANEL_2, border_color=BORDER, text_color=TEXT, font=font(13))
        self.search.pack(fill="x", padx=10, pady=(10, 8))
        self.search.bind("<KeyRelease>", lambda e: self._reset())

        chips = ctk.CTkFrame(box, fg_color="transparent")
        chips.pack(fill="x", padx=10)
        self.chips = {}
        for key, label in [("release", "Release"), ("snapshot", "Snapshot"), ("old", "Stare"), ("installed", "Instalirane"),
                           ("packs", "Modpackovi")]:
            b = ctk.CTkButton(chips, text=label, width=10, height=28, corner_radius=R, font=font(12, True),
                              command=lambda k=key: self._set_filter(k))
            b.pack(side="left", padx=(0, 6))
            self.chips[key] = b

        self.list = ctk.CTkScrollableFrame(box, fg_color=PANEL, corner_radius=0,
                                           scrollbar_button_color=BORDER, scrollbar_button_hover_color=ACCENT_DARK)
        self.list.pack(fill="both", expand=True, padx=4, pady=(8, 6))

        self.bind("<Escape>", lambda e: self.close())
        self.bind("<ButtonPress-1>", self._click_outside, add="+")
        window_fade(self, True, dur=0.16, dy=8)
        self.after(50, self._grab)
        self._style_chips()
        self._fill()

    def _grab(self):
        try:
            self.lift()
            self.grab_set()
            self.search.focus_set()
        except Exception:
            pass

    def _click_outside(self, e):
        x, y = self.winfo_rootx(), self.winfo_rooty()
        if not (x <= e.x_root <= x + self.winfo_width() and y <= e.y_root <= y + self.winfo_height()):
            self.close()

    def close(self):
        if getattr(self, "_closing", False):
            return
        self._closing = True
        try:
            self.grab_release()
        except Exception:
            pass
        window_fade(self, False, dur=0.13, dy=8, then=self.destroy)

    def _set_filter(self, key):
        self.filter = key
        self._style_chips()
        self._reset()

    def _style_chips(self):
        for k, b in self.chips.items():
            on = k == self.filter
            b.configure(fg_color=ACCENT if on else PANEL_2, hover_color=ACCENT_HOVER if on else BORDER,
                        text_color=ON_ACCENT if on else MUTED)

    def _reset(self):
        self.shown = self.PAGE
        self._fill()
        try:
            self.list.__dict__.get("_nyx_scroll", {})["y"] = None
            self.list._parent_canvas.yview_moveto(0)
        except Exception:
            pass

    def _versions(self):
        q = self.search.get().strip().lower()
        out = []
        for v in self.app.media.versions:
            t = v["type"]
            if q:
                if q not in v["id"].lower():
                    continue
            elif self.filter == "release" and t != "release":
                continue
            elif self.filter == "snapshot" and t != "snapshot":
                continue
            elif self.filter == "old" and not t.startswith("old_"):
                continue
            elif self.filter == "installed" and not is_installed(v["id"]):
                continue
            out.append(v)
        return out

    def _section(self, text):
        ctk.CTkLabel(self.list, text=text, font=font(11, True), text_color=ACCENT).pack(anchor="w", padx=8, pady=(6, 2))

    def _row(self, title, sub, active, command, badge=None, on_delete=None):
        base = ACCENT_DARK if active else PANEL
        r = ctk.CTkFrame(self.list, height=40, corner_radius=R, fg_color=base, cursor="hand2")
        r.pack(fill="x", padx=2, pady=1)
        r.pack_propagate(False)
        lt = ctk.CTkLabel(r, text=title, font=font(14, True), text_color=ACCENT if active else TEXT)
        lt.pack(side="left", padx=(12, 8))
        widgets = [r, lt]
        if badge:
            lb = ctk.CTkLabel(r, text=badge, font=font(10, True), text_color=ON_ACCENT, fg_color=ACCENT,
                              corner_radius=9, height=18)
            lb.pack(side="left")
            widgets.append(lb)
        if on_delete:
            db = ctk.CTkButton(r, text="🗑", width=30, height=28, corner_radius=14, fg_color="transparent",
                               hover_color=BORDER, text_color=RED, font=font(13), command=on_delete)
            db.pack(side="right", padx=(0, 6))
        ls = ctk.CTkLabel(r, text=sub, font=font(11), text_color=MUTED)
        ls.pack(side="right", padx=(12, 4) if on_delete else 12)
        widgets.append(ls)
        for w in widgets:
            w.bind("<Button-1>", lambda e: command())
            if not active:
                w.bind("<Enter>", lambda e: r.configure(fg_color=PANEL_2))
                w.bind("<Leave>", lambda e: r.configure(fg_color=base))

    def _packs(self):
        q = self.search.get().strip().lower()
        packs = sorted((self.app.cfg.get("modpacks") or {}).values(),
                       key=lambda r: -(r.get("last_played") or r.get("installed") or 0))
        if q:
            return [r for r in packs if q in r["title"].lower() or q in str(r.get("mc", "")).lower()]
        return packs if self.filter in ("packs", "installed") else []

    def _fill_packs(self, cur):
        packs = self._packs()
        if self.filter == "packs" and not packs and not self.search.get().strip():
            self._section("MOJI MODPACKOVI")
            ctk.CTkLabel(self.list, text="Još nisi skinuo nijedan modpack.", font=font(12),
                         text_color=MUTED).pack(anchor="w", padx=8, pady=6)
            ghost_button(self.list, "Nađi modpack  →", self._go_packs, height=32, size=12).pack(fill="x", padx=6, pady=6)
            return
        if not packs:
            return
        self._section(f"MOJI MODPACKOVI  ·  {len(packs)}")
        for r in packs:
            ln = LOADER_NAME.get(r.get("loader"), r.get("loader", ""))
            title = r["title"] if len(r["title"]) <= 22 else r["title"][:21] + "…"
            sub = f"{ln} {r.get('mc', '')} · {r.get('files', 0)} modova"
            self._row(title, sub, cur.get("modpack") == r["id"], lambda x=r["id"]: self._choose("modpack", x), "MODPACK",
                      on_delete=lambda rec=r: self._delete_pack(rec))

    def _delete_pack(self, rec):
        page = self.app.pages.get("modpacks")
        if page is None:
            return
        try:
            self.grab_release()
        except Exception:
            pass
        ok = page._remove(rec, parent=self)
        if not self.winfo_exists():
            return
        if ok and self.current and self.current.get("modpack") == rec["id"]:
            self.current = self.app.pages["home"].selected()
        self._fill()
        self._grab()

    def _go_packs(self):
        self.close()
        self.app.show("modpacks")

    def _fill(self):
        for w in self.list.winfo_children():
            w.destroy()
        cur = self.current or {}
        self._fill_packs(cur)
        if self.filter == "packs" and not self.search.get().strip():
            return
        if not self.app.media.versions:
            self._section("VERZIJE")
            ctk.CTkLabel(self.list, text="Učitavam listu sa Mojang servera…\nProveri internet ako ovo dugo stoji.",
                         font=font(12), text_color=MUTED, justify="left").pack(anchor="w", padx=8, pady=6)
            return

        vers = self._versions()
        latest_rel = self.app.media.latest.get("release")
        latest_snap = self.app.media.latest.get("snapshot")
        self._section(f"MINECRAFT VERZIJE  ·  {len(vers)}")
        if not vers:
            ctk.CTkLabel(self.list, text="Nema verzija za ovaj filter.", font=font(12),
                         text_color=MUTED).pack(anchor="w", padx=8, pady=6)
        for v in vers[:self.shown]:
            vid = v["id"]
            badge = "NAJNOVIJA" if vid in (latest_rel, latest_snap) else None
            sub = TYPE_LABEL.get(v["type"], v["type"]) + " · " + v.get("releaseTime", "")[:10]
            if is_installed(vid):
                sub = "✓ instalirana · " + sub
            self._row(vid, sub, cur.get("is_version") and not cur.get("modpack") and cur.get("version") == vid,
                      lambda x=vid: self._choose("version", x), badge)
        if len(vers) > self.shown:
            ghost_button(self.list, f"Prikaži još ({len(vers) - self.shown})", self._more,
                         height=32, size=12).pack(fill="x", padx=6, pady=6)

    def _more(self):
        self.shown += self.PAGE
        self._fill()

    def _choose(self, kind, value):
        self.on_pick(kind, value)
        self.close()



# ---------- Verzije ----------
class VersionsPage(ctk.CTkFrame):
    PAGE = 30

    def __init__(self, master, app: Launcher):
        super().__init__(master, fg_color=BG, corner_radius=0)
        self.app = app
        self.limit = self.PAGE
        self.dl = None          # {"id", "stage", "cur", "max"} dok traje skidanje
        self.dl_widgets = None  # (progress bar, label) u redu koji se skida
        self._built = []        # potpisi redova koji su već nacrtani (da se lista ne pravi iznova bez potrebe)
        self._more_n = None
        self._more_btn = None
        self._pending = []
        self._anim_i = 0
        self._build_job = None
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=24, pady=(24, 8))
        ctk.CTkLabel(head, text="Verzije", font=font(26, True), text_color=TEXT).pack(side="left")
        self.count = ctk.CTkLabel(head, text="", font=font(12), text_color=MUTED)
        self.count.pack(side="left", padx=12, pady=(8, 0))

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=24, pady=(0, 10))
        self.kind = ctk.CTkSegmentedButton(bar, values=["Release", "Snapshot", "Stare", "Skinute"],
                                           corner_radius=R, selected_color=SEG_SEL, selected_hover_color=SEG_SEL_HOVER,
                                           text_color=TEXT, height=36, command=lambda _: self._reset())
        self.kind.set("Release")
        self.kind.pack(side="left")
        self.query = ctk.CTkEntry(bar, placeholder_text="Traži verziju, npr. 1.20", height=36, corner_radius=R,
                                  fg_color=PANEL, border_color=BORDER, text_color=TEXT, width=240)
        self.query.pack(side="right")
        self.query.bind("<KeyRelease>", lambda e: self._reset())

        self.list = ctk.CTkScrollableFrame(self, fg_color=BG, corner_radius=0)
        self.list.pack(fill="both", expand=True, padx=16, pady=(0, 12))

    def media_ready(self):
        self.refresh()          # pravi se i kad stranica nije otvorena, da bude spremna

    def _reset(self):
        self.limit = self.PAGE
        self.refresh()

    def _filtered(self):
        kind = self.kind.get()
        q = self.query.get().strip().lower()
        out = []
        for v in self.app.media.versions:
            t = v["type"]
            if kind == "Release" and t != "release":
                continue
            if kind == "Snapshot" and t != "snapshot":
                continue
            if kind == "Stare" and not t.startswith("old_"):
                continue
            if kind == "Skinute" and not is_installed(v["id"]):
                continue
            if q and q not in v["id"].lower():
                continue
            out.append(v)
        return out

    def _clear(self):
        if self._build_job:
            try:
                self.after_cancel(self._build_job)
            except Exception:
                pass
            self._build_job = None
        self._pending = []
        self._anim_i = 0
        self.dl_widgets = None
        self._built = []
        self._more_n = None
        self._more_btn = None
        for w in self.list.winfo_children():
            w.destroy()

    def _message(self, text, color=MUTED):
        self._clear()
        ctk.CTkLabel(self.list, text=text, font=font(13), text_color=color).pack(pady=40)

    def refresh(self):
        """Pravi listu samo kad se nešto stvarno promenilo; inače je stara lista odmah spremna.
        Novi redovi se dodaju u malim delovima, pa animacija i prozor ne koče."""
        if not self.app.media.ready:
            self._clear()
            skeleton(self.list, 6, 70)
            return
        if not self.app.media.versions:
            self._message("Nema interneta, ne mogu da učitam listu verzija.", RED)
            return
        items = self._filtered()
        self.count.configure(text=f"{len(items)} verzija")
        if not items:
            self._message("Ništa nije pronađeno.")
            return
        latest = self.app.media.latest
        shown = items[:self.limit]
        cfg = self.app.cfg
        sigs = [(v["id"], get_loader(cfg, v["id"]), is_installed(v["id"]),
                 bool(self.dl and self.dl["id"] == v["id"])) for v in shown]
        more = len(items) - self.limit
        target = [s for s in sigs]
        if target == self._built + [x[1] for x in self._pending] and more == self._more_n:
            if self.dl:
                self._draw_dl()
            return                                    # ništa novo -> nema ponovnog crtanja
        n = len(self._built)
        if n and not self._pending and sigs[:n] == self._built:
            # npr. "Prikaži još": zadrži postojeće redove, samo dodaj nove
            if self._more_btn is not None:
                self._more_btn.destroy()
                self._more_btn = None
            start = n
            self._anim_i = 0
        else:
            self._clear()
            start = 0
        lat = (latest.get("release"), latest.get("snapshot"))
        self._pending = [((v, v["id"] in lat), sigs[i]) for i, v in enumerate(shown) if i >= start]
        self._more_n = more
        # dok traje prelaz između stranica, sačekaj da se završi (glatka animacija)
        wait = int(max(0.0, getattr(self.app, "_page_anim_end", 0) - time.perf_counter()) * 1000)
        self._build_job = self.after(wait + 1, self._build_chunk)

    def _build_chunk(self):
        self._build_job = None
        t0 = time.perf_counter()
        while self._pending and time.perf_counter() - t0 < 0.012:
            (v, is_latest), sig = self._pending.pop(0)
            try:
                self._row(v, is_latest)
                if self._anim_i < 10:            # prvih 10 redova uplovi jedan po jedan
                    float_in(self._last_row, delay=self._anim_i * 45)
                self._anim_i += 1
            except Exception:
                pass
            self._built.append(sig)
        if self._pending:
            self._build_job = self.after(1, self._build_chunk)
        elif self._more_n and self._more_n > 0 and self._more_btn is None:
            self._more_btn = ghost_button(self.list, f"Prikaži još ({self._more_n})", self._more, height=36)
            self._more_btn.pack(fill="x", padx=8, pady=8)

    def _more(self):
        self.limit += self.PAGE
        self.refresh()

    def _row(self, v, is_latest):
        vid = v["id"]
        c = card(self.list)
        c.pack(fill="x", padx=8, pady=4)
        self._last_row = c
        thumb = ctk.CTkLabel(c, text="◈", width=96, height=54, fg_color=ACCENT_DARK, text_color=ACCENT,
                             font=font(20, True), corner_radius=R)
        thumb.pack(side="left", padx=8, pady=8)
        url = self.app.media.version_image(vid)
        if url:
            self.app.with_image(url, 96, 54, lambda im, l=thumb: set_icon(l, im), rounded=10)

        txt = ctk.CTkFrame(c, fg_color="transparent")
        txt.pack(side="left", fill="x", expand=True, padx=6)
        title = ctk.CTkFrame(txt, fg_color="transparent")
        title.pack(anchor="w")
        ctk.CTkLabel(title, text=vid, font=font(16, True), text_color=TEXT).pack(side="left")
        if is_latest:
            ctk.CTkLabel(title, text=" NAJNOVIJA ", font=font(10, True), text_color=ON_ACCENT,
                         fg_color=ACCENT, corner_radius=9, height=18).pack(side="left", padx=8)
        date = v.get("releaseTime", "")[:10]
        ctk.CTkLabel(txt, text=f"{TYPE_LABEL.get(v['type'], v['type'])} · {date}", font=font(12),
                     text_color=MUTED).pack(anchor="w")

        right = ctk.CTkFrame(c, fg_color="transparent")
        right.pack(side="right", padx=12)
        accent_button(right, "▶  Igraj", lambda: self._play(vid), width=96, height=34, size=12,
                      radius=17).pack(side="right")
        lid = get_loader(self.app.cfg, vid)
        menu = ctk.CTkOptionMenu(
            right, values=[LOADER_NAME[x] for x in loaders_for(vid)], width=118, height=34, corner_radius=17,
            fg_color=ACCENT_DARK if lid != "vanilla" else PANEL_2,
            button_color=ACCENT_DARK if lid != "vanilla" else PANEL_2, button_hover_color=BORDER,
            dropdown_fg_color=PANEL, dropdown_hover_color=ACCENT_DARK, dropdown_text_color=TEXT,
            text_color=ACCENT_LIGHT if lid != "vanilla" else TEXT, font=font(12, True), dropdown_font=font(12),
            command=lambda name, v=vid: self._set_loader(v, name))
        menu.set(LOADER_NAME[lid])
        menu.pack(side="right", padx=(6, 8))
        if self.dl and self.dl["id"] == vid:
            box = ctk.CTkFrame(right, fg_color="transparent")
            box.pack(side="right", padx=8)
            lbl = ctk.CTkLabel(box, text="", font=font(11), text_color=ACCENT, width=200, anchor="e")
            lbl.pack(anchor="e")
            bar = SmoothProgressBar(box, width=200, height=6, corner_radius=3, progress_color=ACCENT, fg_color=BORDER)
            bar.pack(anchor="e", pady=(2, 0))
            self.dl_widgets = (bar, lbl)
            self._draw_dl()
        elif is_installed(vid):
            ctk.CTkButton(right, text="Obriši", width=60, height=32, corner_radius=R, fg_color="transparent",
                          hover_color="#2a1214", text_color=RED, font=font(12),
                          command=lambda: self._delete(vid)).pack(side="right", padx=6)
            ctk.CTkLabel(right, text="✓ Skinuto", font=font(12, True), text_color=ACCENT).pack(side="right", padx=6)
        else:
            ghost_button(right, "⬇ Skini", lambda: self._install(vid), width=80, height=32, size=12).pack(side="right", padx=6)

    STAGES = (("download libraries", "Skidam biblioteke"), ("download assets", "Skidam zvukove i teksture"),
              ("install java", "Skidam Javu"), ("runtime", "Skidam Javu"),
              ("installation complete", "Završavam"))

    def _stage_name(self, text):
        """Vrati novu fazu samo za glavne korake; za pojedinačne fajlove None."""
        t = str(text).lower()
        for key, name in self.STAGES:
            if t.startswith(key) or key in t and key == "runtime":
                return name
        return None

    def _draw_dl(self):
        if not self.dl or not self.dl_widgets:
            return
        bar, lbl = self.dl_widgets
        try:
            frac = min(self.dl["cur"] / max(self.dl["max"], 1), 1)
            bar.set(frac)
            lbl.configure(text=f"{self.dl['stage']}  {int(frac * 100)}%")
        except Exception:
            self.dl_widgets = None  # red je obrisan (promena filtera)

    def _install(self, vid):
        if self.app.busy:
            self.app.set_status("Sačekaj da se završi trenutno skidanje", RED)
            return
        self.app.busy = True
        lid = get_loader(self.app.cfg, vid)
        self.dl = {"id": vid, "stage": "Skidam igru", "cur": 0, "max": 1}
        self.app.set_status(f"Skidam {vid}…")
        self.refresh()

        def status(text):
            stage = self._stage_name(text)
            if stage and stage != self.dl["stage"]:
                self.dl["stage"] = stage
                self.app.set_status(f"{vid}: {stage}…")
                self._draw_dl()

        def progress(v):
            self.dl["cur"] = int(v)
            self.app.set_progress(v)
            self._draw_dl()

        def maximum(m):
            self.dl["max"] = max(int(m), 1)
            self.app.set_max(m)

        cb = {"setStatus": lambda t: self.app.ui(status, t),
              "setProgress": lambda v: self.app.ui(progress, v),
              "setMax": lambda m: self.app.ui(maximum, m)}

        def worker():
            try:
                mll.install.install_minecraft_version(vid, str(MC_DIR), callback=cb)
                if not is_installed(vid):
                    raise RuntimeError("skidanje nije završeno")
                done = vid
                if lid != "vanilla":
                    self.dl["stage"] = f"Instaliram {LOADER_NAME[lid]}"
                    self.app.ui(self._draw_dl)
                    install_loader(vid, lid, cb)
                    done = f"{LOADER_NAME[lid]} {vid}"
                self.app.ui(self.app.set_status, f"{done} je skinut ✓ spremno za igru")
            except Exception as e:
                self.app.ui(self.app.set_status, f"Greška pri skidanju {vid}: {e}", RED)
            finally:
                self.app.busy = False
                self.dl = None
                self.dl_widgets = None
                self.app.ui(self.app.progress.set, 0)
                self.app.ui(self.refresh)

        threading.Thread(target=worker, daemon=True).start()

    def _set_loader(self, vid, name):
        lid = LOADER_ID.get(name, "vanilla")
        set_loader(self.app.cfg, vid, lid)
        self.app.save()
        self.app.set_status(f"{vid} → {name}")
        self.refresh()

    def _play(self, vid):
        self.app.cfg["home_pick"] = {"kind": "version", "id": vid}
        self.app.save()
        self.app.launch(self.app.pages["home"].selected())

    def _delete(self, vid):
        if self.app.busy:
            return
        shutil.rmtree(MC_DIR / "versions" / vid, ignore_errors=True)
        self.app.set_status(f"{vid} obrisan")
        self.refresh()


# ---------- Modovi (Modrinth) ----------
class ModsPage(ctk.CTkFrame):
    def __init__(self, master, app: Launcher):
        super().__init__(master, fg_color=BG, corner_radius=0)
        self.app = app
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=(12, 24), pady=(22, 10))
        ctk.CTkLabel(head, text="Modovi", font=font(28, True), text_color=TEXT).pack(side="left")
        ctk.CTkLabel(head, text="Fabric, Forge, Quilt i NeoForge modovi sa Modrinta", font=font(13), text_color=MUTED).pack(side="left", padx=12, pady=(8, 0))
        self.mode = "search"
        self.tabs = ctk.CTkSegmentedButton(head, values=["Pretraga", "Instalirano"], command=self._mode,
                                           height=34, corner_radius=R, fg_color=PANEL_2,
                                           selected_color=ACCENT, selected_hover_color=ACCENT_HOVER,
                                           unselected_color=PANEL_2, unselected_hover_color=BORDER,
                                           text_color=TEXT, font=font(12, True))
        self.tabs.set("Pretraga")
        self.tabs.pack(side="right")
        self._tab_colors()

        bar = card(self, radius=20)
        bar.pack(fill="x", padx=(12, 24), pady=(0, 10))
        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.pack(fill="x", padx=12, pady=12)
        self.query = ctk.CTkEntry(inner, placeholder_text="Pretraži Modrinth…", height=42, corner_radius=R,
                                  fg_color=PANEL_2, border_color=BORDER, text_color=TEXT, font=font(14))
        self.query.pack(side="left", fill="x", expand=True)
        self.query.bind("<Return>", lambda e: self.search())
        self.ver_menu = ctk.CTkOptionMenu(inner, values=["…"], width=150, height=42, corner_radius=R,
                                          fg_color=PANEL_2, button_color=PANEL_2, button_hover_color=BORDER,
                                          dropdown_fg_color=PANEL, dropdown_hover_color=ACCENT_DARK,
                                          text_color=TEXT, font=font(13, True),
                                          command=lambda _: (self._sync_loader(), self.search()))
        self.ver_menu.pack(side="left", padx=8)
        self.loader_menu = ctk.CTkOptionMenu(inner, values=[LOADER_NAME[x] for x in MOD_LOADERS], width=130,
                                             height=42, corner_radius=R, fg_color=PANEL_2, button_color=PANEL_2,
                                             button_hover_color=BORDER, dropdown_fg_color=PANEL,
                                             dropdown_hover_color=ACCENT_DARK, text_color=TEXT,
                                             font=font(13, True), command=self._loader_changed)
        self.loader_menu.pack(side="left", padx=(0, 8))
        accent_button(inner, "Traži", self.search, width=96, height=42, radius=21).pack(side="left")

        chips = ctk.CTkFrame(self, fg_color="transparent")
        chips.pack(fill="x", padx=(12, 24), pady=(0, 8))
        self.chips = chips
        self.category = None
        self.chip_btns = {}
        for key, label in [("optimization", "Optimizacija"), ("decoration", "Grafika"),
                           ("adventure", "Avantura"), ("utility", "Alati"), ("library", "Biblioteke")]:
            b = ghost_button(chips, label, lambda k=key: self._toggle(k), height=30, size=12, radius=15)
            b.pack(side="left", padx=(0, 6))
            self.chip_btns[key] = b

        self.results = ctk.CTkScrollableFrame(self, fg_color=BG, corner_radius=0,
                                              scrollbar_button_color=BORDER, scrollbar_button_hover_color=ACCENT_DARK)
        self.results.pack(fill="both", expand=True, padx=(4, 16), pady=(0, 14))
        self.loaded_key = None

    # ----- Pretraga / Instalirano -----
    def _tab_colors(self):
        try:
            for k, b in self.tabs._buttons_dict.items():
                b.configure(text_color=ON_ACCENT if k == self.tabs.get() else TEXT)
        except Exception:
            pass

    def _mode(self, v):
        self.mode = "installed" if v == "Instalirano" else "search"
        self._tab_colors()
        if self.mode == "installed":
            self.chips.pack_forget()
            self.query.configure(placeholder_text="Filtriraj instalirane modove…")
        else:
            self.chips.pack(fill="x", padx=(12, 24), pady=(0, 8), before=self.results)
            self.query.configure(placeholder_text="Pretraži Modrinth…")
        self.loaded_key = None
        self.search()

    def load_installed(self):
        inst = self.target()
        if not inst:
            self._message("Učitavam verzije…")
            return
        self.loaded_key = (inst["version"], inst["loader"], "installed")
        self._message("Tražim…")
        threading.Thread(target=self._installed_thread, args=(inst,), daemon=True).start()

    def _installed_thread(self, inst):
        files = mod_files(inst)
        err = None
        try:
            info = identify_mods(inst, files) if files else {}
        except Exception as e:
            info, err = {}, e
        self.app.ui(self._show_installed, inst, files, info, err)

    def _show_installed(self, inst, files, info, err=None):
        if self.mode != "installed":
            return
        self._chunk_tok = None
        for w in self.results.winfo_children():
            w.destroy()
        label = f"{LOADER_NAME[inst['loader']]} {inst['version']}"
        if not files:
            self._message(f"Nema instaliranih modova za {label}. Nađi ih u Pretrazi.")
            return
        q = self.query.get().strip().lower()
        shown = [f for f in files if not q or q in f.name.lower() or q in (info.get(f.name, {}).get("title", "").lower())]
        ups = [f for f in files if (info.get(f.name) or {}).get("update")]
        on = sum(1 for f in files if mod_enabled(f))

        top = card(self.results, radius=18)
        top.pack(fill="x", padx=8, pady=(5, 8))
        ctk.CTkLabel(top, text=f"{len(files)} modova · {on} uključeno · {len(ups)} za ažuriranje",
                     font=font(13, True), text_color=TEXT).pack(side="left", padx=16, pady=14)
        ghost_button(top, "📁  Folder", lambda: open_folder(instance_dir(inst) / "mods"), height=34,
                     size=12).pack(side="right", padx=(0, 14))
        if ups:
            self.up_all = emerald_button(top, f"Ažuriraj sve ({len(ups)})",
                                         lambda: self._update_all(inst, ups, info), height=34)
            self.up_all.pack(side="right", padx=8)
        if err:
            ctk.CTkLabel(self.results, text=f"Ne mogu provjeriti Modrinth ({err}). Lista radi i bez toga.",
                         font=font(11), text_color=MUTED).pack(anchor="w", padx=14, pady=(0, 4))

        def one(i, f):
            m = info.get(f.name) or {}
            enabled = mod_enabled(f)
            row = card(self.results, radius=18)
            row.pack(fill="x", padx=8, pady=4)
            title = m.get("title") or f.name.replace(".jar.disabled", "").replace(".jar", "")
            ico = ctk.CTkLabel(row, text=title[:1].upper(), width=44, height=44, fg_color=ACCENT_DARK,
                               corner_radius=12, text_color=ACCENT_LIGHT, font=font(16, True))
            ico.pack(side="left", padx=14, pady=10)
            if m.get("icon"):
                self.app.with_image(m["icon"], 44, 44, lambda im, l=ico: set_icon(l, im), rounded=12, bg=PANEL)
            txt = ctk.CTkFrame(row, fg_color="transparent")
            txt.pack(side="left", fill="x", expand=True, pady=8)
            ctk.CTkLabel(txt, text=title, font=font(14, True), text_color=TEXT if enabled else MUTED,
                         anchor="w").pack(anchor="w")
            sub = f.name if not m.get("version") else f"{m['version']}  ·  {f.name}"
            if not enabled:
                sub = "Ugašen  ·  " + sub
            ctk.CTkLabel(txt, text=sub[:90], font=font(11), text_color=MUTED, anchor="w").pack(anchor="w")
            dele = ctk.CTkButton(row, text="🗑", width=36, height=34, corner_radius=17, fg_color=PANEL_2,
                                 hover_color=RED, text_color=TEXT, font=font(13),
                                 command=lambda: self._delete_mod(inst, f, m))
            dele.pack(side="right", padx=(6, 14))
            sw = ctk.CTkSwitch(row, text="", width=46, progress_color=EMERALD, button_color=ON_ACCENT,
                               button_hover_color="#2a2a2f", command=lambda: self._toggle_mod(inst, f))
            if enabled:
                sw.select()
            sw.pack(side="right", padx=6)
            if m.get("update"):
                b = accent_button(row, f"Ažuriraj → {m['update']['version'][:14]}", None, height=34, radius=17)
                b.configure(command=lambda: self._update_one(inst, f, m["update"], b))
                b.pack(side="right", padx=6)
        build_in_chunks(self, shown, one)

    def _in_game_block(self):
        if getattr(self.app, "in_game", False):
            self.app.set_status("Zatvori igru prije mijenjanja modova.", RED)
            return True
        return False

    def _toggle_mod(self, inst, f):
        if self._in_game_block():
            self.load_installed()
            return
        try:
            new = toggle_mod(f)
            self.app.set_status(f"{'Uključen' if mod_enabled(new) else 'Ugašen'}: {new.name.split('.jar')[0]}")
        except Exception as e:
            self.app.set_status(f"Ne mogu promijeniti mod ({e})", RED)
        self.load_installed()

    def _delete_mod(self, inst, f, m):
        from tkinter import messagebox
        if self._in_game_block():
            return
        name = m.get("title") or f.name
        if not messagebox.askyesno(APP_NAME, f"Obrisati mod „{name}“?", icon="warning", default="no", parent=self):
            return
        try:
            f.unlink()
            if m.get("pid"):
                unmark_mod(inst, m["pid"])
            self.app.set_status(f"Obrisan: {name}")
        except Exception as e:
            self.app.set_status(f"Ne mogu obrisati mod ({e})", RED)
        self.load_installed()

    def _update_one(self, inst, f, upd, btn):
        if self._in_game_block():
            return
        btn.configure(text="Skidam…", state="disabled")

        def work():
            try:
                update_mod_file(inst, f, upd)
                self.app.ui(self.app.set_status, f"Ažurirano: {upd['filename']} ✓")
            except Exception as e:
                self.app.ui(self.app.set_status, f"Ažuriranje nije uspjelo ({e})", RED)
            self.app.ui(self.load_installed)
        threading.Thread(target=work, daemon=True).start()

    def _update_all(self, inst, files, info):
        if self._in_game_block():
            return
        self.up_all.configure(text="Ažuriram…", state="disabled")

        def work():
            ok = 0
            for f in files:
                try:
                    update_mod_file(inst, f, info[f.name]["update"])
                    ok += 1
                except Exception:
                    pass
            self.app.ui(self.app.set_status, f"Ažurirano {ok} od {len(files)} modova ✓")
            self.app.ui(self.load_installed)
        threading.Thread(target=work, daemon=True).start()

    def _toggle(self, key):
        self.category = None if self.category == key else key
        for k, b in self.chip_btns.items():
            on = k == self.category
            b.configure(fg_color=ACCENT_DARK if on else PANEL_2, text_color=ACCENT_LIGHT if on else TEXT,
                        border_color=ACCENT if on else BORDER)
        self.loaded_key = None
        self.search()

    def _versions(self):
        rel = self.app.media.release_ids()[:40]
        home = self.app.pages["home"].selected()
        cur = home["version"] if home else None
        if cur and cur not in rel:
            rel = [cur] + rel
        return rel or ([cur] if cur else ["…"])

    def media_ready(self):
        if self.app.current == "mods":
            self.refresh()

    def refresh(self):
        vals = self._versions()
        self.ver_menu.configure(values=vals)
        home = self.app.pages["home"].selected()
        if self.loaded_key is None or self.ver_menu.get() not in vals:
            self.ver_menu.set(home["version"] if home else vals[0])
        self._sync_loader()
        k = self.key()
        if k and self.mode == "installed":
            k = k + ("installed",)
        if self.loaded_key != k:
            self.search()

    def _sync_loader(self):
        v = self.ver_menu.get()
        if v in ("…", "-", ""):
            return
        self.loader_menu.configure(values=[LOADER_NAME[x] for x in MOD_LOADERS if loader_supported(x, v)])
        self.loader_menu.set(LOADER_NAME[mods_loader(self.app.cfg, v)])

    def _loader_changed(self, name):
        v = self.ver_menu.get()
        if v in ("…", "-", ""):
            return
        set_loader(self.app.cfg, v, LOADER_ID[name])
        self.app.save()
        self.search()

    def key(self):
        v = self.ver_menu.get()
        return None if v in ("…", "-", "") else (v, LOADER_ID.get(self.loader_menu.get(), "fabric"))

    def target(self):
        k = self.key()
        return loader_instance(*k) if k else None

    def _message(self, text):
        self._chunk_tok = None          # zaustavi pravljenje stare liste
        for w in self.results.winfo_children():
            w.destroy()
        if text in ("Tražim…", "Učitavam verzije…"):
            skeleton(self.results, 6, 76)
            return
        ctk.CTkLabel(self.results, text=text, font=font(13), text_color=MUTED).pack(pady=30)

    def search(self):
        if self.mode == "installed":
            self.load_installed()
            return
        inst = self.target()
        if not inst:
            self._message("Učitavam verzije…")
            return
        self.loaded_key = (inst["version"], inst["loader"])
        self._message("Tražim…")
        q = self.query.get().strip()
        threading.Thread(target=self._search_thread, args=(q, inst), daemon=True).start()

    def _search_thread(self, q, inst):
        try:
            hits = search_mods(inst["version"], q, self.category, loader=inst["loader"])
            if self.mode != "search":
                return
            self.after(0, self._show, hits, inst)
        except Exception as e:
            self.after(0, self._message, f"Greška pri pretrazi: {e}")

    def _show(self, hits, inst):
        for w in self.results.winfo_children():
            w.destroy()
        if not hits:
            self._message(f"Nema rezultata za {LOADER_NAME[inst['loader']]} {inst['version']}.")
            return
        marker = installed_mod_ids(inst)

        def one(i, h):
            row = card(self.results, radius=18)
            row.pack(fill="x", padx=8, pady=5)
            lift_card(row)
            if i < 10:
                float_in(row, delay=i * 45)
            ico = ctk.CTkLabel(row, text=h["title"][:1].upper(), width=50, height=50, fg_color=ACCENT_DARK,
                               corner_radius=12, text_color=ACCENT_LIGHT, font=font(18, True))
            ico.pack(side="left", padx=14, pady=12)
            if h.get("icon_url"):
                self.app.with_image(h["icon_url"], 50, 50, lambda im, l=ico: set_icon(l, im),
                                    rounded=12, bg=PANEL)
            txt = ctk.CTkFrame(row, fg_color="transparent")
            txt.pack(side="left", fill="x", expand=True, pady=10)
            t = ctk.CTkFrame(txt, fg_color="transparent")
            t.pack(anchor="w")
            ctk.CTkLabel(t, text=h["title"], font=font(15, True), text_color=TEXT).pack(side="left")
            ctk.CTkLabel(t, text=f"  od {h.get('author', '')}", font=font(12), text_color=MUTED).pack(side="left")
            ctk.CTkLabel(txt, text=f"{h['description'][:95]}", font=font(12), text_color=MUTED,
                         anchor="w").pack(anchor="w")
            ctk.CTkLabel(txt, text=f"{mod_category(h)}  ·  {fmt_num(h['downloads'])} preuzimanja", font=font(11),
                         text_color=ACCENT_LIGHT, anchor="w").pack(anchor="w")
            if h["project_id"] in marker:
                ctk.CTkLabel(row, text="Instalirano ✓", font=font(12, True), text_color=MUTED,
                             width=110).pack(side="right", padx=16)
            else:
                btn = accent_button(row, "Instaliraj", None, width=110, height=36, radius=18)
                btn.configure(command=lambda p=h, b=btn: self._install(p, inst, b))
                btn.pack(side="right", padx=16)
        build_in_chunks(self, hits, one)

    def _install(self, hit, inst, btn):
        btn.configure(text="Skidam…", state="disabled")
        threading.Thread(target=self._install_thread, args=(hit, inst, btn), daemon=True).start()

    def _install_thread(self, hit, inst, btn):
        try:
            install_mod(hit["project_id"], inst)
            self.after(0, lambda: success_morph(btn, "Instalirano ✓"))
            self.app.ui(self._installed, hit["title"], inst)
        except Exception as e:
            self.after(0, lambda: btn.configure(text="Greška", state="normal", fg_color=RED))
            self.app.ui(self.app.set_status, f"Greška: {e}", RED)

    def _installed(self, title, inst):
        set_loader(self.app.cfg, inst["version"], inst["loader"])   # modovi rade samo sa svojim loaderom
        self.app.cfg["home_pick"] = {"kind": "version", "id": inst["version"]}
        self.app.save()
        self.app.set_status(f"{title} instaliran ✓  ({LOADER_NAME[inst['loader']]} {inst['version']})")


class ModpacksPage(ctk.CTkFrame):
    """Gotovi modpackovi sa Modrinta: traži, instaliraj jednim klikom, igraj."""

    def __init__(self, master, app: Launcher):
        super().__init__(master, fg_color=BG, corner_radius=0)
        self.app = app
        self.category = None
        self.loaded_key = None
        self.installing = None
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=(12, 24), pady=(22, 10))
        ctk.CTkLabel(head, text="Modpackovi", font=font(28, True), text_color=TEXT).pack(side="left")
        ctk.CTkLabel(head, text="Gotovi paketi modova sa Modrinta, jedan klik i igraš", font=font(13),
                     text_color=MUTED).pack(side="left", padx=12, pady=(8, 0))

        # ----- Moji modpackovi -----
        self.mine_wrap = ctk.CTkFrame(self, fg_color="transparent")
        self._mine_shown = False
        ctk.CTkLabel(self.mine_wrap, text="MOJI MODPACKOVI", font=font(11, True),
                     text_color=ACCENT_LIGHT).pack(anchor="w", padx=4)
        self.mine_row = ctk.CTkScrollableFrame(self.mine_wrap, fg_color="transparent", orientation="horizontal",
                                               height=96, scrollbar_button_color=BORDER,
                                               scrollbar_button_hover_color=ACCENT_DARK)
        self.mine_row.pack(fill="x", pady=(4, 10))

        # ----- Pretraga -----
        self.bar = card(self, radius=20)
        self.bar.pack(fill="x", padx=(12, 24), pady=(0, 10))
        inner = ctk.CTkFrame(self.bar, fg_color="transparent")
        inner.pack(fill="x", padx=12, pady=12)
        self.query = ctk.CTkEntry(inner, placeholder_text="Pretraži modpackove…", height=42, corner_radius=R,
                                  fg_color=PANEL_2, border_color=BORDER, text_color=TEXT, font=font(14))
        self.query.pack(side="left", fill="x", expand=True)
        self.query.bind("<Return>", lambda e: self.search())
        self.ver_menu = ctk.CTkOptionMenu(inner, values=["Sve verzije"], width=150, height=42, corner_radius=R,
                                          fg_color=PANEL_2, button_color=PANEL_2, button_hover_color=BORDER,
                                          dropdown_fg_color=PANEL, dropdown_hover_color=ACCENT_DARK,
                                          text_color=TEXT, font=font(13, True), command=lambda _: self.search())
        self.ver_menu.pack(side="left", padx=8)
        accent_button(inner, "Traži", self.search, width=96, height=42, radius=21).pack(side="left")

        chips = ctk.CTkFrame(self, fg_color="transparent")
        chips.pack(fill="x", padx=(12, 24), pady=(0, 8))
        self.chip_btns = {}
        for key, label in [("adventure", "Avantura"), ("optimization", "Optimizacija"), ("technology", "Tehnologija"),
                           ("magic", "Magija"), ("multiplayer", "Multiplayer"), ("quests", "Questovi")]:
            b = ghost_button(chips, label, lambda k=key: self._toggle(k), height=30, size=12, radius=15)
            b.pack(side="left", padx=(0, 6))
            self.chip_btns[key] = b

        self.chips_row = chips
        self.results = ctk.CTkScrollableFrame(self, fg_color=BG, corner_radius=0,
                                              scrollbar_button_color=BORDER, scrollbar_button_hover_color=ACCENT_DARK)
        self.results.pack(fill="both", expand=True, padx=(4, 16), pady=(0, 14))
        self.detail = None
        self.detail_hit = None
        self.refresh_mine()

    # ----- moji -----
    def packs(self):
        return self.app.cfg.setdefault("modpacks", {})

    def refresh_mine(self):
        if not getattr(self, "_recovered", False):
            self._recovered = True
            try:
                if recover_modpacks(self.app.cfg):
                    self.app.save()
                    self.app.after(200, lambda: self.app.pages.get("home") and self.app.pages["home"].refresh())
            except Exception:
                pass
        for w in self.mine_row.winfo_children():
            w.destroy()
        packs = sorted(self.packs().values(), key=lambda r: -(r.get("last_played") or r.get("installed") or 0))
        if not packs:
            if self._mine_shown:
                self.mine_wrap.pack_forget()
                self._mine_shown = False
            return
        if not self._mine_shown:
            self.mine_wrap.pack(fill="x", padx=(12, 24), before=self.bar)
            self._mine_shown = True
        for rec in packs:
            c = card(self.mine_row, radius=18, width=300, height=84)
            c.pack(side="left", padx=(0, 10))
            c.pack_propagate(False)
            ico = ctk.CTkLabel(c, text=rec["title"][:1].upper(), width=52, height=52, fg_color=ACCENT_DARK,
                               corner_radius=12, text_color=ACCENT_LIGHT, font=font(18, True))
            ico.pack(side="left", padx=(14, 10))
            if rec.get("icon"):
                self.app.with_image(rec["icon"], 52, 52, lambda im, l=ico: set_icon(l, im),
                                    rounded=12, bg=PANEL)
            txt = ctk.CTkFrame(c, fg_color="transparent")
            txt.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(txt, text=rec["title"][:18], font=font(13, True), text_color=TEXT, anchor="w").pack(anchor="w")
            ctk.CTkLabel(txt, text=f"{LOADER_NAME.get(rec['loader'], rec['loader'])} {rec['mc']} · {rec.get('files', 0)} modova",
                         font=font(11), text_color=MUTED, anchor="w").pack(anchor="w")
            ctk.CTkButton(txt, text="Ukloni", width=10, height=18, fg_color="transparent", hover_color=PANEL_2,
                          text_color=MUTED, font=font(11), command=lambda r=rec: self._remove(r)).pack(anchor="w")
            accent_button(c, "▶", lambda r=rec: self.app.launch(modpack_instance(r)), width=44, height=44,
                          size=15, radius=22).pack(side="right", padx=14)

    def _remove(self, rec, parent=None):
        """Obriše modpack (fajlove i zapis) nakon potvrde. Vrati True ako je obrisan."""
        from tkinter import messagebox
        if getattr(self.app, "in_game", False):
            messagebox.showwarning(APP_NAME, "Zatvori igru prije brisanja modpacka.", parent=parent or self)
            return False
        if not messagebox.askyesno(
                APP_NAME, f"Obrisati modpack „{rec['title']}“?\n\n"
                          f"Obrisaće se svi njegovi modovi i postavke (svjetovi ostaju u .felyx/svjetovi).\nOvo se ne može vratiti.",
                icon="warning", default="no", parent=parent or self):
            return False
        self.packs().pop(rec["id"], None)
        if (self.app.cfg.get("home_pick") or {}).get("id") == rec["id"]:
            self.app.cfg.pop("home_pick", None)
        self.app.save()
        try:
            self.app.pages["home"].refresh()
        except Exception:
            pass
        try:
            root = Path(rec["dir"]).resolve()
            if MODPACK_DIR.resolve() in root.parents:
                unlink_shared(root)   # svjetovi i screenshotovi ostaju u .felyx
                shutil.rmtree(root, ignore_errors=True)
        except Exception:
            pass
        self.refresh_mine()
        self.loaded_key = None
        if self.detail is not None:
            self._detail_play_btn()
            self._fill_detail()
        else:
            self.search()
        self.app.set_status(f"{rec['title']} obrisan")
        return True

    # ----- pretraga -----
    def _toggle(self, key):
        self.category = None if self.category == key else key
        for k, b in self.chip_btns.items():
            on = k == self.category
            b.configure(fg_color=ACCENT_DARK if on else PANEL_2, text_color=ACCENT_LIGHT if on else TEXT,
                        border_color=ACCENT if on else BORDER)
        self.search()

    def media_ready(self):
        if self.app.current == "modpacks":
            self.refresh()

    def refresh(self):
        vals = ["Sve verzije"] + self.app.media.release_ids()[:40]
        self.ver_menu.configure(values=vals)
        if self.ver_menu.get() not in vals:
            self.ver_menu.set("Sve verzije")
        if self.loaded_key is None:
            self.search()

    def _version(self):
        v = self.ver_menu.get()
        return None if v in ("Sve verzije", "…", "") else v

    def _message(self, text):
        self._chunk_tok = None          # zaustavi pravljenje stare liste
        for w in self.results.winfo_children():
            w.destroy()
        if text in ("Tražim…", "Učitavam verzije…"):
            skeleton(self.results, 6, 76)
            return
        ctk.CTkLabel(self.results, text=text, font=font(13), text_color=MUTED).pack(pady=30)

    def search(self):
        q = self.query.get().strip()
        ver = self._version()
        self.loaded_key = (q, ver, self.category)
        self._message("Tražim…")
        key = self.loaded_key

        def worker():
            try:
                hits = search_modpacks(q, ver, self.category)
                self.app.ui(self._show, hits, key)
            except Exception as e:
                self.app.ui(self._message, f"Ne mogu učitati modpackove (provjeri internet): {e}")

        threading.Thread(target=worker, daemon=True).start()

    def _show(self, hits, key):
        if key != self.loaded_key:
            return
        for w in self.results.winfo_children():
            w.destroy()
        if not hits:
            self._message("Nema modpackova za tu pretragu.")
            return
        mine = self.packs()

        def one(i, h):
            row = card(self.results, radius=18)
            row.pack(fill="x", padx=8, pady=5)
            lift_card(row)
            if i < 10:
                float_in(row, delay=i * 45)
            ico = ctk.CTkLabel(row, text=h["title"][:1].upper(), width=56, height=56, fg_color=ACCENT_DARK,
                               corner_radius=14, text_color=ACCENT_LIGHT, font=font(20, True))
            ico.pack(side="left", padx=14, pady=12)
            if h.get("icon_url"):
                self.app.with_image(h["icon_url"], 56, 56, lambda im, l=ico: set_icon(l, im),
                                    rounded=14, bg=PANEL)
            txt = ctk.CTkFrame(row, fg_color="transparent")
            txt.pack(side="left", fill="x", expand=True, pady=10)
            t = ctk.CTkFrame(txt, fg_color="transparent")
            t.pack(anchor="w")
            ctk.CTkLabel(t, text=h["title"][:48], font=font(15, True), text_color=TEXT).pack(side="left")
            ctk.CTkLabel(t, text=f"  od {h.get('author', '')}", font=font(12), text_color=MUTED).pack(side="left")
            ctk.CTkLabel(txt, text=h.get("description", "")[:100], font=font(12), text_color=MUTED,
                         anchor="w").pack(anchor="w")
            vers = h.get("versions") or []
            vtxt = vers[-1] if len(vers) == 1 else (f"{vers[0]} – {vers[-1]}" if vers else "")
            meta = [pack_category(h), " / ".join(pack_loaders(h)) or "", vtxt, f"{fmt_num(h['downloads'])} preuzimanja"]
            ctk.CTkLabel(txt, text="  ·  ".join(m for m in meta if m), font=font(11), text_color=ACCENT_LIGHT,
                         anchor="w").pack(anchor="w")
            rec = mine.get(h["project_id"])
            if rec:
                accent_button(row, "▶  Igraj", lambda r=rec: self.app.launch(modpack_instance(r)), width=110,
                              height=36, radius=18).pack(side="right", padx=(6, 16))
            else:
                btn = accent_button(row, "Instaliraj", None, width=110, height=36, radius=18)
                btn.configure(command=lambda p=h, b=btn: self._install(p, b))
                btn.pack(side="right", padx=(6, 16))
            ghost_button(row, "Verzije", lambda p=h: self.open_detail(p), width=90, height=36,
                         radius=18).pack(side="right")
            for w in (row, ico, txt, t) + tuple(txt.winfo_children()) + tuple(t.winfo_children()):
                w.bind("<Button-1>", lambda e, p=h: self.open_detail(p))
                try:
                    w.configure(cursor="hand2")
                except Exception:
                    pass
        build_in_chunks(self, hits, one)

    # ----- detalji modpacka (izbor verzije) -----
    def open_detail(self, hit):
        self.detail_hit = hit
        for w in (self.bar, self.chips_row, self.results):
            w.pack_forget()
        if self._mine_shown:
            self.mine_wrap.pack_forget()
        if self.detail is not None:
            self.detail.destroy()
        d = self.detail = ctk.CTkFrame(self, fg_color="transparent")
        d.pack(fill="both", expand=True, padx=(12, 24), pady=(0, 14))

        top = card(d, radius=20)
        top.pack(fill="x", pady=(0, 10))
        ghost_button(top, "←  Nazad", self.close_detail, width=96, height=34, radius=17).pack(anchor="w", padx=14, pady=(12, 0))
        hrow = ctk.CTkFrame(top, fg_color="transparent")
        hrow.pack(fill="x", padx=14, pady=12)
        ico = ctk.CTkLabel(hrow, text=hit["title"][:1].upper(), width=72, height=72, fg_color=ACCENT_DARK,
                           corner_radius=16, text_color=ACCENT_LIGHT, font=font(26, True))
        ico.pack(side="left", padx=(0, 14))
        if hit.get("icon_url"):
            self.app.with_image(hit["icon_url"], 72, 72, lambda im, l=ico: set_icon(l, im),
                                rounded=16, bg=PANEL)
        info = ctk.CTkFrame(hrow, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(info, text=hit["title"][:60], font=font(20, True), text_color=TEXT, anchor="w").pack(anchor="w")
        ctk.CTkLabel(info, text=f"od {hit.get('author', '')}  ·  {fmt_num(hit.get('downloads', 0))} preuzimanja",
                     font=font(12), text_color=MUTED, anchor="w").pack(anchor="w")
        ctk.CTkLabel(info, text=hit.get("description", ""), font=font(12), text_color=MUTED, anchor="w",
                     justify="left", wraplength=820).pack(anchor="w", pady=(4, 0))
        self.d_play = ctk.CTkFrame(hrow, fg_color="transparent")
        self.d_play.pack(side="right")
        self._detail_play_btn()

        fbar = ctk.CTkFrame(d, fg_color="transparent")
        fbar.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(fbar, text="VERZIJE MODPACKA", font=font(11, True), text_color=ACCENT_LIGHT).pack(side="left", padx=4)
        self.d_beta = ctk.CTkCheckBox(fbar, text="Prikaži beta/alpha", font=font(12), text_color=MUTED,
                                      fg_color=ACCENT, hover_color=ACCENT_HOVER, border_color=BORDER,
                                      checkmark_color=ON_ACCENT, command=self._fill_detail)
        self.d_beta.pack(side="right", padx=(10, 0))
        self.d_ver = ctk.CTkOptionMenu(fbar, values=["Sve verzije"], width=160, height=34, corner_radius=R,
                                       fg_color=PANEL_2, button_color=PANEL_2, button_hover_color=BORDER,
                                       dropdown_fg_color=PANEL, dropdown_hover_color=ACCENT_DARK,
                                       text_color=TEXT, font=font(13, True), command=lambda _: self._fill_detail())
        self.d_ver.pack(side="right")
        ctk.CTkLabel(fbar, text="Minecraft:", font=font(12), text_color=MUTED).pack(side="right", padx=8)

        self.d_list = ctk.CTkScrollableFrame(d, fg_color=BG, corner_radius=0,
                                             scrollbar_button_color=BORDER, scrollbar_button_hover_color=ACCENT_DARK)
        self.d_list.pack(fill="both", expand=True)
        self.d_versions = None
        skeleton(self.d_list, 6, 56)

        def worker(h=hit):
            try:
                vs = modpack_versions(h["project_id"])
                self.app.ui(self._got_versions, h, vs)
            except Exception as e:
                self.app.ui(self._detail_msg, h, f"Ne mogu učitati verzije (provjeri internet): {e}")

        threading.Thread(target=worker, daemon=True).start()

    def _detail_play_btn(self):
        for w in self.d_play.winfo_children():
            w.destroy()
        rec = self.packs().get(self.detail_hit["project_id"]) if self.detail_hit else None
        if rec:
            accent_button(self.d_play, "▶  Igraj", lambda r=rec: self.app.launch(modpack_instance(r)), width=130,
                          height=42, radius=21, size=15).pack()
            ctk.CTkLabel(self.d_play, text=f"Instalirano: {rec.get('pack_version', '')} · {rec['mc']}",
                         font=font(11), text_color=MUTED).pack(pady=(4, 0))
            ctk.CTkButton(self.d_play, text="🗑  Obriši modpack", width=130, height=30, corner_radius=15,
                          fg_color="transparent", hover_color=PANEL_2, border_width=1, border_color=RED,
                          text_color=RED, font=font(12, True),
                          command=lambda r=rec: self._remove(r)).pack(pady=(6, 0))
            ghost_button(self.d_play, "📁  Otvori folder", lambda r=rec: self._open_pack_folder(r), width=130,
                         height=30, radius=15, size=12).pack(pady=(6, 0))

    def _open_pack_folder(self, rec):
        try:
            open_folder(rec["dir"])
            self.app.set_status(f"Folder modpacka: {rec['dir']}", ACCENT_LIGHT)
        except Exception as e:
            self.app.set_status(f"Ne mogu otvoriti folder ({e})", "#f87171")

    def close_detail(self):
        if self.detail is not None:
            self.detail.destroy()
            self.detail = None
        self.detail_hit = None
        self.bar.pack(fill="x", padx=(12, 24), pady=(0, 10))
        self.chips_row.pack(fill="x", padx=(12, 24), pady=(0, 8))
        self.results.pack(fill="both", expand=True, padx=(4, 16), pady=(0, 14))
        if self._mine_shown:
            self.mine_wrap.pack(fill="x", padx=(12, 24), before=self.bar)
        self.refresh_mine()
        self.loaded_key = None
        self.search()

    def _detail_msg(self, hit, text):
        if hit is not self.detail_hit or self.detail is None:
            return
        for w in self.d_list.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.d_list, text=text, font=font(13), text_color=MUTED).pack(pady=30)

    def _got_versions(self, hit, vs):
        if hit is not self.detail_hit or self.detail is None:
            return
        self.d_versions = vs
        if not vs:
            return self._detail_msg(hit, "Ovaj modpack nema verziju koju launcher može instalirati.")
        mcs = []
        for v in vs:
            for g in v.get("game_versions", []):
                if g not in mcs:
                    mcs.append(g)

        def key(g):
            return [int(x) if x.isdigit() else -1 for x in re.split(r"[.\-]", g)]
        try:
            mcs.sort(key=key, reverse=True)
        except Exception:
            pass
        self.d_ver.configure(values=["Sve verzije"] + mcs)
        want = self._version()
        self.d_ver.set(want if want in mcs else "Sve verzije")
        if not any(v.get("version_type") == "release" for v in vs):
            self.d_beta.select()
        self._fill_detail()

    def _fill_detail(self):
        if self.detail is None or self.d_versions is None:
            return
        for w in self.d_list.winfo_children():
            w.destroy()
        mc = self.d_ver.get()
        beta = bool(self.d_beta.get())
        rec = self.packs().get(self.detail_hit["project_id"])
        shown = [v for v in self.d_versions
                 if (mc == "Sve verzije" or mc in v.get("game_versions", []))
                 and (beta or v.get("version_type") == "release")]
        if not shown:
            ctk.CTkLabel(self.d_list, text="Nema verzija za ovaj izbor (probaj uključiti beta).",
                         font=font(13), text_color=MUTED).pack(pady=30)
            return
        for i, v in enumerate(shown[:150]):
            row = card(self.d_list, radius=14)
            row.pack(fill="x", padx=4, pady=4)
            txt = ctk.CTkFrame(row, fg_color="transparent")
            txt.pack(side="left", fill="x", expand=True, padx=14, pady=8)
            t = ctk.CTkFrame(txt, fg_color="transparent")
            t.pack(anchor="w")
            ctk.CTkLabel(t, text=(v.get("name") or v.get("version_number", ""))[:60], font=font(14, True),
                         text_color=TEXT).pack(side="left")
            vt = v.get("version_type", "release")
            if vt != "release":
                ctk.CTkLabel(t, text=f"  {vt.upper()}", font=font(11, True),
                             text_color="#fbbf24" if vt == "beta" else "#f87171").pack(side="left")
            gv = v.get("game_versions", [])
            gtxt = gv[0] if len(gv) == 1 else (f"{gv[0]} – {gv[-1]}" if gv else "")
            loaders = " / ".join(LOADER_NAME.get(l, l.capitalize()) for l in v.get("loaders", []))
            date = (v.get("date_published") or "")[:10]
            ctk.CTkLabel(txt, text="  ·  ".join(x for x in (f"Minecraft {gtxt}", loaders, date) if x),
                         font=font(11), text_color=ACCENT_LIGHT, anchor="w").pack(anchor="w")
            if rec and rec.get("pack_version_id") == v.get("id"):
                accent_button(row, "▶  Igraj", lambda r=rec: self.app.launch(modpack_instance(r)), width=110,
                              height=34, radius=17).pack(side="right", padx=14)
            else:
                btn = accent_button(row, "Instaliraj", None, width=110, height=34, radius=17)
                btn.configure(command=lambda vv=v, b=btn: self._install(self.detail_hit, b, chosen=vv))
                btn.pack(side="right", padx=14)

    # ----- instalacija -----
    def _install(self, hit, btn, chosen=None):
        if self.app.busy:
            self.app.set_status("Sačekaj da se završi trenutno skidanje…")
            return
        self.app.busy = True
        btn.configure(text="Skidam…", state="disabled")
        ver = self._version()

        def progress(text, cur, total):
            def upd():
                self.app.set_status(text)
                self.app.set_max(total)
                self.app.set_progress(cur)
            self.app.ui(upd)

        def worker():
            try:
                rec = install_modpack(hit, ver, progress, chosen=chosen)
                self.app.ui(self._installed, rec, btn)
            except Exception as e:
                try:
                    BASE.mkdir(parents=True, exist_ok=True)
                    with open(BASE / "modpack_greska.log", "a", encoding="utf-8") as lf:
                        lf.write(f"\n--- {time.ctime()}  {hit.get('title')} ---\n{traceback.format_exc()}")
                except Exception:
                    pass
                msg = f"{type(e).__name__}: {e}"

                def fail():
                    try:
                        btn.configure(text="Probaj ponovo", state="normal", fg_color=RED)
                    except Exception:
                        pass
                    self.app.set_status(f"Greška: {msg}", RED)
                    from tkinter import messagebox
                    messagebox.showerror(APP_NAME, f"{hit.get('title')} se nije instalirao.\n\n{msg}\n\n"
                                                   f"Detalji su u: {BASE / 'modpack_greska.log'}")
                self.app.ui(fail)
            finally:
                self.app.busy = False

        threading.Thread(target=worker, daemon=True).start()

    def _installed(self, rec, btn):
        self.packs()[rec["id"]] = rec
        self.app.cfg["home_pick"] = {"kind": "modpack", "id": rec["id"]}
        self.app.save()
        try:
            self.app.pages["home"].refresh()
        except Exception:
            pass
        self.app.set_status(f"{rec['title']} spreman ✓  Izabran je i na Početnoj, samo pritisni Igraj.")
        try:
            success_morph(btn, "▶  Igraj", final_fg=ACCENT, final_text_color=ON_ACCENT, enable=True,
                          command=lambda r=rec: self.app.launch(modpack_instance(r)))
        except Exception:
            pass
        if self.detail is not None:
            self._detail_play_btn()
            self.after(900, self._fill_detail)
        else:
            self.refresh_mine()
        lname = LOADER_NAME.get(rec["loader"], rec["loader"])
        self.app.set_status(f"{rec['title']} instaliran ✓  ({lname} {rec['mc']})")


# ---------- Podešavanja ----------
# ===================== SKIN (offline) =====================
SKINS_DIR = BASE / "skins"
SKINS_INDEX = SKINS_DIR / "index.json"


def skins_load():
    try:
        data = json.loads(SKINS_INDEX.read_text(encoding="utf-8"))
        return [s for s in data if (SKINS_DIR / f"{s['id']}.png").exists()]
    except Exception:
        return []


def skins_save(items):
    SKINS_DIR.mkdir(parents=True, exist_ok=True)
    SKINS_INDEX.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")


def skin_path(sid):
    return SKINS_DIR / f"{sid}.png"


def skin_validate(path):
    """Vrati (slika, greška). Minecraft prima PNG 64×64 (novi) ili 64×32 (stari format)."""
    try:
        im = Image.open(path)
        im.load()
    except Exception:
        return None, "To nije ispravna slika."
    if im.size not in ((64, 64), (64, 32)):
        return None, f"Skin mora biti 64×64 ili 64×32 px (ovaj je {im.size[0]}×{im.size[1]})."
    return im.convert("RGBA"), None


def skin_guess_slim(im):
    """Slim (Alex) skinovi imaju prazan dio desno od ruke (x 54–55, y 20–31)."""
    if im.size != (64, 64):
        return False
    a = im.getchannel("A")
    return all(a.getpixel((x, y)) == 0 for x in (54, 55) for y in range(20, 32))


def _crop(im, x, y, w, h):
    return im.crop((x, y, x + w, y + h))


def skin_render(im, slim=False, side="front", scale=10):
    """Ravan prikaz lika (spreda ili straga) iz teksture skina, s drugim slojem (jakna, kapa…)."""
    legacy = im.size == (64, 32)
    aw = 3 if slim else 4
    out = Image.new("RGBA", (16, 32), (0, 0, 0, 0))

    def put(part, x, y, flip=False):
        if flip:
            part = ImageOps.mirror(part)
        out.alpha_composite(part, (x, y))

    def overlay(x, y, w, h):
        if legacy:
            return None
        p = _crop(im, x, y, w, h)
        return p if p.getchannel("A").getextrema()[1] > 0 else None

    def hat(x, y):
        p = _crop(im, x, y, 8, 8)
        a = p.getchannel("A")
        if a.getextrema() == (255, 255) and legacy:   # stari skinovi znaju imati punu crnu "kapu"
            return None
        return p if a.getextrema()[1] > 0 else None

    if side == "front":
        parts = [
            ((8, 8, 8, 8), None, (4, 0)), ((20, 20, 8, 12), (20, 36), (4, 8)),
            ((44, 20, aw, 12), (44, 36), (4 - aw, 8)),                       # desna ruka (lijevo na ekranu)
            ((4, 20, 4, 12), (4, 36), (4, 20)),                                # desna noga
        ]
        larm, lleg = ((36, 52, aw, 12), (52, 52)), ((20, 52, 4, 12), (4, 52))
        lpos_arm, lpos_leg = (12, 8), (8, 20)
        hat_xy = (40, 8)
        r_arm_legacy, r_leg_legacy = (44, 20, aw, 12), (4, 20, 4, 12)
    else:
        parts = [
            ((24, 8, 8, 8), None, (4, 0)), ((32, 20, 8, 12), (32, 36), (4, 8)),
            ((52 - (1 if slim else 0), 20, aw, 12), (52 - (1 if slim else 0), 36), (12, 8)),   # desna ruka straga
            ((12, 20, 4, 12), (12, 36), (8, 20)),
        ]
        larm = ((44 - (1 if slim else 0), 52, aw, 12), (60 - (1 if slim else 0), 52))
        lleg = ((28, 52, 4, 12), (12, 52))
        lpos_arm, lpos_leg = (4 - aw, 8), (4, 20)
        hat_xy = (56, 8)
        r_arm_legacy, r_leg_legacy = (52 - (1 if slim else 0), 20, aw, 12), (12, 20, 4, 12)

    for (x, y, w, h), ov, pos in parts:
        put(_crop(im, x, y, w, h), *pos)
        if ov:
            o = overlay(ov[0], ov[1], w, h)
            if o:
                put(o, *pos)
    # lijeva ruka / noga (stari 64×32 skinovi nemaju svoje, pa se preslika desna)
    for (src, ov), pos, rl in ((larm, lpos_arm, r_arm_legacy), (lleg, lpos_leg, r_leg_legacy)):
        if legacy:
            put(_crop(im, *rl), *pos, flip=True)
        else:
            put(_crop(im, *src), *pos)
            o = overlay(ov[0], ov[1], src[2], src[3])
            if o:
                put(o, *pos)
    h_ = hat(*hat_xy)
    if h_:
        put(h_, 4, 0)
    return out.resize((16 * scale, 32 * scale), Image.NEAREST)


def skin_head(im, size=40):
    head = _crop(im, 8, 8, 8, 8)
    hat = _crop(im, 40, 8, 8, 8)
    if hat.getchannel("A").getextrema() != (255, 255) or im.size == (64, 64):
        head.alpha_composite(hat)
    return head.resize((size, size), Image.NEAREST)


def skin_stage(figures, w, h, gap=26):
    """Postavi likove na tamnu 'binu' s blagim sjajem i sjenom ispod nogu."""
    from PIL import ImageDraw
    stage = Image.new("RGBA", (w, h), _rgb(PANEL) + (255,))
    glow = ImageOps.invert(Image.radial_gradient("L")).resize((w, h)).point(lambda p: int(p * 0.12))
    stage = Image.composite(Image.new("RGBA", (w, h), _rgb(ACCENT) + (255,)), stage, glow)
    total = sum(f.width for f in figures) + gap * (len(figures) - 1)
    x = (w - total) // 2
    for f in figures:
        y = (h - f.height) // 2 - 6
        sh = Image.new("L", (w, h), 0)
        cx, cy = x + f.width // 2, y + f.height + 6
        ImageDraw.Draw(sh).ellipse((cx - f.width // 2, cy - 7, cx + f.width // 2, cy + 7), fill=110)
        sh = sh.filter(ImageFilter.GaussianBlur(6))
        stage = Image.composite(Image.new("RGBA", (w, h), (0, 0, 0, 255)), stage, sh)
        stage.alpha_composite(f, (x, y))
        x += f.width + gap
    return stage


# ===================== PLAŠTEVI (cape) =====================
CAPES_DIR = BASE / "capes"
CAPES_INDEX = CAPES_DIR / "index.json"


def capes_load():
    try:
        data = json.loads(CAPES_INDEX.read_text(encoding="utf-8"))
        return [c for c in data if (CAPES_DIR / f"{c['id']}.png").exists()]
    except Exception:
        return []


def capes_save(items):
    CAPES_DIR.mkdir(parents=True, exist_ok=True)
    CAPES_INDEX.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")


def cape_path(cid):
    return CAPES_DIR / f"{cid}.png"


def cape_validate(path):
    """Vrati (slika 64×32, greška). Prima 64×32, veće 2:1 (128×64, 256×128…) i stari 22×17 format."""
    try:
        im = Image.open(path)
        im.load()
        im = im.convert("RGBA")
    except Exception:
        return None, "To nije ispravna slika."
    w, h = im.size
    if (w, h) == (22, 17):
        out = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
        out.paste(im, (0, 0))
        return out, None
    if w == h * 2 and w >= 64 and w % 64 == 0:
        return (im if w == 64 else im.resize((64, 32), Image.NEAREST)), None
    return None, f"Plašt mora biti PNG 64×32 (ili 128×64, 22×17). Ovaj je {w}×{h}."


def cape_front(im, scale=6):
    """Vanjska strana plašta (ono što drugi vide straga)."""
    return _crop(im, 1, 1, 10, 16).resize((10 * scale, 16 * scale), Image.NEAREST)


def default_skin():
    """Obični lik kad još nemaš svoj skin (da se plašt ima na kome vidjeti)."""
    from PIL import ImageDraw
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin, hair = (198, 142, 106, 255), (74, 50, 34, 255)
    shirt, pants, shoe = (43, 179, 177, 255), (58, 58, 168, 255), (60, 60, 64, 255)
    d.rectangle((0, 0, 31, 15), fill=skin)
    d.rectangle((8, 0, 15, 7), fill=hair)
    d.rectangle((0, 8, 31, 9), fill=hair)
    d.rectangle((24, 8, 31, 15), fill=hair)
    d.point([(9, 12), (14, 12)], fill=(255, 255, 255, 255))
    d.point([(10, 12), (13, 12)], fill=(70, 60, 160, 255))
    d.rectangle((11, 14, 12, 14), fill=(120, 70, 50, 255))
    d.rectangle((16, 16, 39, 31), fill=shirt)
    for x0, y0 in ((40, 16), (32, 48)):
        d.rectangle((x0, y0, x0 + 15, y0 + 15), fill=skin)
        d.rectangle((x0, y0 + 4, x0 + 15, y0 + 7), fill=shirt)
        d.rectangle((x0 + 4, y0, x0 + 7, y0 + 3), fill=shirt)
    for x0, y0 in ((0, 16), (16, 48)):
        d.rectangle((x0, y0, x0 + 15, y0 + 15), fill=pants)
        d.rectangle((x0, y0 + 13, x0 + 15, y0 + 15), fill=shoe)
    return im


# ---------- 3D pregled lika (crta se u Pythonu, bez dodatnih biblioteka) ----------
def _mm(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _mv(m, v):
    return (m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
            m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
            m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2])


def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return ((1, 0, 0), (0, c, -s), (0, s, c))


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, 0, s), (0, 1, 0), (-s, 0, c))


_RY180 = ((-1, 0, 0), (0, 1, 0), (0, 0, -1))
_I3 = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


class SkinModel3D:
    """Minecraft lik u 3D: glava, tijelo, ruke, noge, drugi sloj i plašt. Hoda u mjestu i plašt se njiše."""

    PITCH = 0.2
    LIGHT = (-0.35, 0.55, 0.76)
    LEVELS = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0)

    def __init__(self, skin, slim=False, cape=None):
        skin = skin.convert("RGBA")
        legacy = skin.size == (64, 32)
        aw = 3 if slim else 4
        self.parts = {}
        P = self.parts

        def part(name, pivot):
            P[name] = {"pivot": pivot, "faces": []}
            return P[name]["faces"]

        f = part("head", (0, 24, 0))
        f += self._box(skin, 0, 0, 8, 8, 8, (-4, 4, 0, 8, -4, 4), opaque=True)
        hat = _crop(skin, 40, 8, 8, 8).getchannel("A").getextrema()
        if not (legacy and hat == (255, 255)):
            f += self._box(skin, 32, 0, 8, 8, 8, (-4, 4, 0, 8, -4, 4), inflate=0.5)
        f = part("body", (0, 24, 0))
        f += self._box(skin, 16, 16, 8, 12, 4, (-4, 4, -12, 0, -2, 2), opaque=True)
        if not legacy:
            f += self._box(skin, 16, 32, 8, 12, 4, (-4, 4, -12, 0, -2, 2), inflate=0.25)
        h = aw / 2
        arm = (-h, h, -10, 2, -2, 2)
        leg = (-2, 2, -12, 0, -2, 2)
        f = part("rarm", (-4 - h, 22, 0))
        f += self._box(skin, 40, 16, aw, 12, 4, arm, opaque=True)
        if not legacy:
            f += self._box(skin, 40, 32, aw, 12, 4, arm, inflate=0.25)
        f = part("larm", (4 + h, 22, 0))
        if legacy:
            f += self._box(skin, 40, 16, aw, 12, 4, arm, opaque=True, mirror=True)
        else:
            f += self._box(skin, 32, 48, aw, 12, 4, arm, opaque=True)
            f += self._box(skin, 48, 48, aw, 12, 4, arm, inflate=0.25)
        f = part("rleg", (-2, 12, 0))
        f += self._box(skin, 0, 16, 4, 12, 4, leg, opaque=True)
        if not legacy:
            f += self._box(skin, 0, 32, 4, 12, 4, leg, inflate=0.25)
        f = part("lleg", (2, 12, 0))
        if legacy:
            f += self._box(skin, 0, 16, 4, 12, 4, leg, opaque=True, mirror=True)
        else:
            f += self._box(skin, 16, 48, 4, 12, 4, leg, opaque=True)
            f += self._box(skin, 0, 48, 4, 12, 4, leg, inflate=0.25)
        if cape is not None:
            f = part("cape", (0, 24, -2))
            f += self._box(cape.convert("RGBA"), 0, 0, 10, 16, 1, (-5, 5, -16, 0, 0, 1))

    @staticmethod
    def _pad(t):
        w, h = t.size
        p = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
        p.paste(t, (1, 1))
        p.paste(t.crop((0, 0, w, 1)), (1, 0))
        p.paste(t.crop((0, h - 1, w, h)), (1, h + 1))
        p.paste(p.crop((1, 0, 2, h + 2)), (0, 0))
        p.paste(p.crop((w, 0, w + 1, h + 2)), (w + 1, 0))
        return p

    def _box(self, im, u, v, w, h, d, box, inflate=0.0, opaque=False, mirror=False):
        x0, x1, y0, y1, z0, z1 = box
        e = inflate
        x0, x1, y0, y1, z0, z1 = x0 - e, x1 + e, y0 - e, y1 + e, z0 - e, z1 + e
        uv = {"top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d), "right": (u, v + d, d, h),
              "front": (u + d, v + d, w, h), "left": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h)}
        if mirror:
            uv["right"], uv["left"] = uv["left"], uv["right"]
        geo = [
            ("top", (x0, y1, z0), (x1, y1, z0), (x0, y1, z1), (0, 1, 0)),
            ("bottom", (x0, y0, z1), (x1, y0, z1), (x0, y0, z0), (0, -1, 0)),
            ("right", (x0, y1, z0), (x0, y1, z1), (x0, y0, z0), (-1, 0, 0)),
            ("front", (x0, y1, z1), (x1, y1, z1), (x0, y0, z1), (0, 0, 1)),
            ("left", (x1, y1, z1), (x1, y1, z0), (x1, y0, z1), (1, 0, 0)),
            ("back", (x1, y1, z0), (x0, y1, z0), (x1, y0, z0), (0, 0, -1)),
        ]
        faces = []
        for name, p0, p1, p2, n in geo:
            tx, ty, tw, th = uv[name]
            if tw <= 0 or th <= 0:
                continue
            t = im.crop((tx, ty, tx + tw, ty + th))
            if mirror:
                t = ImageOps.mirror(t)
            if opaque:
                t = t.convert("RGB").convert("RGBA")
            elif t.getchannel("A").getextrema()[1] == 0:
                continue
            pad = self._pad(t)
            r, g, b, a = pad.split()
            levels = []
            for k in self.LEVELS:
                rgb = Image.merge("RGB", (r, g, b)).point(lambda c, k=k: int(c * k))
                rgb.putalpha(a)
                levels.append(rgb)
            faces.append({"tex": levels, "tw": tw, "th": th, "p": (p0, p1, p2), "n": n})
        return faces

    def render(self, canvas, yaw, t, s, cx, cy, walk=True):
        from PIL import ImageDraw, ImageChops
        W, H = canvas.size
        view = _mm(_rx(self.PITCH), _ry(yaw))
        sw = math.sin(t * 2 * math.pi / 1.15) * 0.5 if walk else 0.0
        rot = {"head": _ry(math.sin(t * 0.9) * 0.18), "body": _I3,
               "rarm": _rx(sw), "larm": _rx(-sw), "rleg": _rx(-sw * 0.9), "lleg": _rx(sw * 0.9),
               "cape": _mm(_rx(0.32 + 0.16 * abs(sw) + 0.05 * math.sin(t * 3.3)), _RY180)}
        L = self.LIGHT
        draw = []
        for name, pt in self.parts.items():
            m = _mm(view, rot.get(name, _I3))
            pv = pt["pivot"]
            base = _mv(view, (pv[0], pv[1] - 16, pv[2]))
            for fc in pt["faces"]:
                n = _mv(m, fc["n"])
                if n[2] <= 0.03:
                    continue
                pts = []
                for q in fc["p"]:
                    r = _mv(m, q)
                    pts.append((cx + s * (base[0] + r[0]), cy - s * (base[1] + r[1]), base[2] + r[2]))
                light = 0.5 + 0.5 * max(0.0, n[0] * L[0] + n[1] * L[1] + n[2] * L[2])
                lvl = min(5, max(0, int((light - 0.5) / 0.1 + 0.5)))
                depth = (pts[1][2] + pts[2][2]) / 2
                draw.append((depth, fc, pts, lvl))
        draw.sort(key=lambda x: x[0])
        d = 0.2
        for _, fc, pts, lvl in draw:
            (x0, y0, _), (x1, y1, _), (x2, y2, _) = pts
            tw, th = fc["tw"], fc["th"]
            eux, euy = (x1 - x0) / tw, (y1 - y0) / tw
            evx, evy = (x2 - x0) / th, (y2 - y0) / th
            det = eux * evy - evx * euy
            if abs(det) < 1e-6:
                continue
            q0 = (x0 - d * (eux + evx), y0 - d * (euy + evy))
            q1 = (x1 + d * (eux - evx), y1 + d * (euy - evy))
            q2 = (x2 + d * (evx - eux), y2 + d * (evy - euy))
            q3 = (x1 + x2 - x0 + d * (eux + evx), y1 + y2 - y0 + d * (euy + evy))
            xs, ys = (q0[0], q1[0], q2[0], q3[0]), (q0[1], q1[1], q2[1], q3[1])
            ox, oy = max(0, int(math.floor(min(xs)))), max(0, int(math.floor(min(ys))))
            ex, ey = min(W, int(math.ceil(max(xs)))), min(H, int(math.ceil(max(ys))))
            bw, bh = ex - ox, ey - oy
            if bw <= 0 or bh <= 0:
                continue
            ia, ib = evy / det, -evx / det
            ic, id_ = -euy / det, eux / det
            dx, dy = ox - x0, oy - y0
            data = (ia, ib, ia * dx + ib * dy + 1, ic, id_, ic * dx + id_ * dy + 1)
            img = fc["tex"][lvl].transform((bw, bh), Image.AFFINE, data, resample=Image.NEAREST)
            mask = Image.new("L", (bw, bh), 0)
            ImageDraw.Draw(mask).polygon([(q0[0] - ox, q0[1] - oy), (q1[0] - ox, q1[1] - oy),
                                          (q3[0] - ox, q3[1] - oy), (q2[0] - ox, q2[1] - oy)], fill=255)
            img.putalpha(ImageChops.multiply(img.getchannel("A"), mask))
            canvas.alpha_composite(img, (ox, oy))
        return canvas


# ===================== SKIN U IGRI (offline) =====================
# Kako radi: launcher pokrene mali lokalni "skin server" (127.0.0.1) koji govori isti jezik kao Mojangov
# (Yggdrasil API), a authlib-injector (Java agent) kaže Minecraftu da skinove pita njega umjesto Mojanga.
# Teksture se potpisuju našim RSA ključem, pa ih i nove verzije (1.20.2+) prihvate.
AUTHLIB_JAR = BASE / "authlib-injector.jar"
AUTHLIB_META_URL = "https://authlib-injector.yushi.moe/artifact/latest.json"
AUTHLIB_FALLBACK = ("https://github.com/yushijinhun/authlib-injector/releases/download/v1.2.8/authlib-injector-1.2.8.jar",
                    "9c7f4343e6c82034958ffb48c14a2cb0c85928be7283103ce17da00c6d5a7b10")
SKIN_KEY_FILE = BASE / "skin_server_key.json"


def ensure_authlib_injector():
    """Skine authlib-injector (~300 KB) jednom i provjeri SHA-256."""
    if AUTHLIB_JAR.exists() and AUTHLIB_JAR.stat().st_size > 50_000:
        return AUTHLIB_JAR
    url, sha = AUTHLIB_FALLBACK
    try:
        with urllib.request.urlopen(urllib.request.Request(AUTHLIB_META_URL, headers={"User-Agent": APP_NAME}), timeout=10) as r:
            meta = json.loads(r.read().decode())
        url, sha = meta["download_url"], meta["checksums"]["sha256"]
    except Exception:
        pass
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": APP_NAME}), timeout=30) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != sha:
        raise RuntimeError("authlib-injector se nije ispravno skinuo (pogrešan checksum)")
    AUTHLIB_JAR.parent.mkdir(parents=True, exist_ok=True)
    tmp = AUTHLIB_JAR.with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(AUTHLIB_JAR)
    return AUTHLIB_JAR


# --- RSA (čisti Python, bez dodatnih biblioteka) ---
def _is_probable_prime(n, rounds=40):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    import random
    rng = random.SystemRandom()
    for _ in range(rounds):
        x = pow(rng.randrange(2, n - 2), d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _small_primes(limit=2000):
    sieve = bytearray([1]) * limit
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(limit ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(sieve[i * i::i]))
    return [i for i in range(limit) if sieve[i]]


_SMALL_PRIMES = _small_primes()


def _gen_prime(bits):
    while True:
        n = int.from_bytes(os.urandom(bits // 8), "big") | (1 << (bits - 1)) | (1 << (bits - 2)) | 1
        if any(n % p == 0 for p in _SMALL_PRIMES[1:]):
            continue
        if _is_probable_prime(n):
            return n


def skin_server_key():
    """RSA ključ (2048 bit) kojim se potpisuju skinovi; napravi se jednom i čuva u .felyx."""
    try:
        k = json.loads(SKIN_KEY_FILE.read_text())
        return int(k["n"], 16), int(k["e"], 16), int(k["d"], 16)
    except Exception:
        pass
    e = 65537
    while True:
        p, q = _gen_prime(1024), _gen_prime(1024)
        phi = (p - 1) * (q - 1)
        if p != q and math.gcd(e, phi) == 1:
            break
    n, d = p * q, pow(e, -1, phi)
    SKIN_KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    SKIN_KEY_FILE.write_text(json.dumps({"n": hex(n), "e": hex(e), "d": hex(d)}))
    return n, e, d


def _der_len(n):
    if n < 0x80:
        return bytes([n])
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(b)]) + b


def _der(tag, body):
    return bytes([tag]) + _der_len(len(body)) + body


def _der_int(v):
    b = v.to_bytes((v.bit_length() + 8) // 8, "big")   # vodeća 0 da ostane pozitivan
    return _der(0x02, b)


def rsa_public_der(n, e):
    rsa_key = _der(0x30, _der_int(n) + _der_int(e))
    algo = _der(0x30, _der(0x06, bytes.fromhex("2a864886f70d010101")) + b"\x05\x00")
    return _der(0x30, algo + _der(0x03, b"\x00" + rsa_key))


def rsa_public_pem(n, e):
    import base64
    b = base64.b64encode(rsa_public_der(n, e)).decode()
    return "-----BEGIN PUBLIC KEY-----\n" + "\n".join(b[i:i + 64] for i in range(0, len(b), 64)) + "\n-----END PUBLIC KEY-----\n"


def rsa_sign_sha1(data, n, d):
    """PKCS#1 v1.5 potpis sa SHA-1 (isto što koristi Mojang za teksture)."""
    import base64
    digest_info = bytes.fromhex("3021300906052b0e03021a05000414") + hashlib.sha1(data).digest()
    k = (n.bit_length() + 7) // 8
    em = b"\x00\x01" + b"\xff" * (k - len(digest_info) - 3) + b"\x00" + digest_info
    sig = pow(int.from_bytes(em, "big"), d, n)
    return base64.b64encode(sig.to_bytes(k, "big")).decode()


def java_offline_uuid(name):
    """UUID koji offline serveri daju igraču (Java UUID.nameUUIDFromBytes)."""
    h = bytearray(hashlib.md5(("OfflinePlayer:" + name).encode()).digest())
    h[6] = (h[6] & 0x0F) | 0x30
    h[8] = (h[8] & 0x3F) | 0x80
    return h.hex()


class SkinServer:
    """Lokalni Yggdrasil server: Minecraft (preko authlib-injectora) od njega dobije tvoj skin."""

    def __init__(self):
        import base64
        from http.server import ThreadingHTTPServer
        self.n, self.e, self.d = skin_server_key()
        self.profile = None              # {"name", "ids", "skin": bytes, "hash", "model"}
        srv = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, code, body=None, ctype="application/json"):
                if isinstance(body, (dict, list)):
                    body = json.dumps(body).encode()
                self.send_response(code)
                if body is not None:
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(body)))
                else:
                    self.send_header("Content-Length", "0")
                self.end_headers()
                if body:
                    self.wfile.write(body)

            def do_GET(self):
                try:
                    u = urllib.parse.urlsplit(self.path)
                    q = urllib.parse.parse_qs(u.query)
                    p = u.path.rstrip("/")
                    if p == "":
                        return self._send(200, srv.metadata())
                    if p == "/status":
                        return self._send(200, {"status": "ok"})
                    if p.startswith("/textures/"):
                        pr = srv.profile
                        h = p.split("/")[-1]
                        if pr and pr["skin"] and h == pr["hash"]:
                            return self._send(200, pr["skin"], "image/png")
                        if pr and pr.get("cape") and h == pr["cape_hash"]:
                            return self._send(200, pr["cape"], "image/png")
                        return self._send(404, {"error": "Not Found"})
                    if p.startswith("/sessionserver/session/minecraft/profile/"):
                        pid = p.split("/")[-1].replace("-", "").lower()
                        pr = srv.profile
                        if pr and pid in pr["ids"]:
                            return self._send(200, srv.profile_json(pid))
                        return self._send(204)
                    if p == "/sessionserver/session/minecraft/hasJoined":
                        pr = srv.profile
                        if pr and (q.get("username") or [""])[0] == pr["name"]:
                            return self._send(200, srv.profile_json(pr["main"]))
                        return self._send(204)
                    if p.startswith(("/api/users/profiles/minecraft/", "/users/profiles/minecraft/")):
                        pr = srv.profile
                        if pr and p.split("/")[-1].lower() == pr["name"].lower():
                            return self._send(200, {"id": pr["main"], "name": pr["name"]})
                        return self._send(204)
                    if p == "/minecraftservices/publickeys":
                        key = base64.b64encode(rsa_public_der(srv.n, srv.e)).decode()
                        return self._send(200, {"profilePropertyKeys": [{"publicKey": key}],
                                                "playerCertificateKeys": [{"publicKey": key}]})
                    if p in ("/minecraftservices/player/attributes", "/minecraftservices/privileges"):
                        return self._send(200, {
                            "privileges": {"onlineChat": {"enabled": True}, "multiplayerServer": {"enabled": True},
                                           "multiplayerRealms": {"enabled": False}, "telemetry": {"enabled": False}},
                            "profanityFilterPreferences": {"profanityFilterOn": False},
                            "banStatus": {"bannedScopes": {}}})
                    if p == "/minecraftservices/minecraft/profile":
                        pr = srv.profile
                        if pr:
                            skins = [{"id": pr["hash"], "state": "ACTIVE", "url": srv.texture_url(pr["hash"]),
                                      "variant": "SLIM" if pr["model"] == "slim" else "CLASSIC"}] if pr["skin"] else []
                            capes = [{"id": pr["cape_hash"], "state": "ACTIVE", "url": srv.texture_url(pr["cape_hash"]),
                                      "alias": APP_NAME}] if pr.get("cape") else []
                            return self._send(200, {"id": pr["main"], "name": pr["name"], "skins": skins, "capes": capes})
                    return self._send(404, {"error": "Not Found", "path": p})
                except Exception as ex:
                    try:
                        self._send(500, {"error": str(ex)})
                    except Exception:
                        pass

            def do_POST(self):
                try:
                    ln = int(self.headers.get("Content-Length") or 0)
                    raw = self.rfile.read(ln) if ln else b""
                    p = urllib.parse.urlsplit(self.path).path.rstrip("/")
                    if p == "/sessionserver/session/minecraft/join":
                        return self._send(204)
                    if p in ("/api/profiles/minecraft", "/profiles/minecraft"):
                        names = json.loads(raw or b"[]")
                        pr = srv.profile
                        out = [{"id": pr["main"], "name": pr["name"]}] if pr and any(
                            str(x).lower() == pr["name"].lower() for x in names) else []
                        return self._send(200, out)
                    return self._send(404, {"error": "Not Found", "path": p})
                except Exception as ex:
                    try:
                        self._send(500, {"error": str(ex)})
                    except Exception:
                        pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        self.url = f"http://127.0.0.1:{self.port}/"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def metadata(self):
        return {"meta": {"serverName": APP_NAME, "implementationName": f"{APP_NAME} skin server",
                         "implementationVersion": "1", "feature.non_email_login": True},
                "skinDomains": ["127.0.0.1", "localhost"],
                "signaturePublickey": rsa_public_pem(self.n, self.e)}

    def texture_url(self, h=None):
        return f"http://127.0.0.1:{self.port}/textures/{h or self.profile['hash']}"

    def set_player(self, name, launch_uuid, skin_png, model, cape_png=None):
        main = launch_uuid.replace("-", "").lower()
        self.profile = {"name": name, "main": main, "ids": {main, java_offline_uuid(name)},
                        "skin": skin_png, "hash": hashlib.sha256(skin_png).hexdigest() if skin_png else None,
                        "model": model, "cape": cape_png,
                        "cape_hash": hashlib.sha256(cape_png).hexdigest() if cape_png else None}

    def profile_json(self, pid):
        import base64
        pr = self.profile
        textures = {}
        if pr["skin"]:
            skin = {"url": self.texture_url(pr["hash"])}
            if pr["model"] == "slim":
                skin["metadata"] = {"model": "slim"}
            textures["SKIN"] = skin
        if pr.get("cape"):
            textures["CAPE"] = {"url": self.texture_url(pr["cape_hash"])}
        tex = {"timestamp": int(time.time() * 1000), "profileId": pid, "profileName": pr["name"],
               "signatureRequired": True, "textures": textures}
        value = base64.b64encode(json.dumps(tex).encode()).decode()
        return {"id": pid, "name": pr["name"], "properties": [
            {"name": "textures", "value": value, "signature": rsa_sign_sha1(value.encode(), self.n, self.d)}]}


_SKIN_SERVER = None


# ===================== KOZMETIKA (drugi sloj glave) =====================
COSMETICS = [
    ("kruna", "Kruna", "👑"),
    ("naocare", "Naočare", "🕶"),
    ("maska", "Maska", "😷"),
    ("kapa", "Kapa", "🧢"),
    ("usi_macka", "Mačje uši", "🐱"),
    ("usi_mis", "Mišje uši", "🐭"),
    ("rogovi", "Rogovi", "😈"),
    ("aureola", "Aureola", "😇"),
    ("slusalice", "Slušalice", "🎧"),
    ("bandana", "Bandana", "🧣"),
    ("ninja", "Ninja traka", "🥷"),
    ("brkovi", "Brkovi", "🥸"),
    ("brada", "Brada", "🧔"),
    ("povez", "Gusarski povez", "🏴‍☠️"),
    ("monokl", "Monokl", "🧐"),
    ("cvijet", "Cvijet", "🌸"),
    ("rumenilo", "Rumeni obrazi", "☺"),
]
# stvari na istom dijelu glave se zamjenjuju (uključiš jednu, druga se skine)
COSMETIC_SLOTS = {
    "kruna": "vrh", "kapa": "vrh", "usi_macka": "vrh", "usi_mis": "vrh", "rogovi": "vrh",
    "aureola": "vrh", "slusalice": "vrh", "bandana": "vrh", "ninja": "vrh",
    "naocare": "oci", "povez": "oci", "monokl": "oci",
    "maska": "usta", "brkovi": "usta", "brada": "usta",
    "cvijet": "bok", "rumenilo": "obrazi",
}

# lice glave na drugom sloju: (x, y) početak u teksturi, širina 8, visina 8
_HEAD_FACES = {"top": (40, 0), "right": (32, 8), "front": (40, 8), "left": (48, 8), "back": (56, 8)}


def _shade(c, k):
    return tuple(max(0, min(255, int(v * k + (20 if k > 1 else 0)))) for v in c[:3]) + (255,)


def _dominant(im, box, ignore=None):
    """Najčešća (zaokružena) boja u dijelu teksture, preskačući providno i boje slične 'ignore'."""
    counts = {}
    for p in im.crop(box).getdata():
        if p[3] < 200:
            continue
        q = (p[0] // 24 * 24 + 12, p[1] // 24 * 24 + 12, p[2] // 24 * 24 + 12)
        if ignore and sum(abs(a - b) for a, b in zip(q, ignore)) < 70:
            continue
        counts[q] = counts.get(q, 0) + 1
    return max(counts, key=counts.get) if counts else None


def cosmetic_color(im):
    """Boja za kapu i masku: glavna boja odjeće, da paše uz bilo koji skin."""
    im = im.convert("RGBA")
    face = _dominant(im, (8, 8, 16, 16))
    body = im.crop((20, 20, 28, 32)).copy()
    if im.size == (64, 64):
        body.alpha_composite(im.crop((20, 36, 28, 48)))
    tmp = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    tmp.paste(body, (0, 0))
    col = _dominant(tmp, (0, 0, 8, 12), ignore=face)
    if col is None or (face and sum(abs(a - b) for a, b in zip(col, face)) < 90):
        col = (46, 46, 52)
    return col


def apply_cosmetics(skin, names):
    """Vrati kopiju skina s nacrtanom kozmetikom na drugom sloju glave."""
    im = skin.convert("RGBA").copy()
    names = [n for n, _, _ in COSMETICS if n in (names or [])]
    if not names:
        return im
    px = im.load()
    # stari skinovi često imaju neprovidan "smeće" drugi sloj; igra ga sakrije, pa ga očisti prije crtanja
    if im.size == (64, 32) and _crop(im, 40, 8, 8, 8).getchannel("A").getextrema() == (255, 255):
        for x in range(32, 64):
            for y in range(0, 16):
                px[x, y] = (0, 0, 0, 0)

    def put(face, col, row, c):
        ox, oy = _HEAD_FACES[face]
        if 0 <= col < 8 and 0 <= row < 8 and c:
            px[ox + col, oy + row] = c

    def side_cols(face, n):
        """Kolone bočne strane najbliže licu (n komada)."""
        return range(8 - n, 8) if face == "right" else range(0, n)

    cloth = cosmetic_color(im)
    base, dark, light = _shade(cloth, 1.0), _shade(cloth, 0.68), _shade(cloth, 1.25)
    hair_c = _dominant(im, (8, 0, 16, 8)) or (90, 60, 40)
    if sum(hair_c) > 600:            # skoro bijela kosa: malo potamni da se vidi
        hair_c = tuple(int(v * 0.85) for v in hair_c)
    hair, hair_d, hair_l = _shade(hair_c, 1.0), _shade(hair_c, 0.7), _shade(hair_c, 1.2)
    pink, pink_d = (255, 150, 180, 255), (230, 110, 150, 255)
    four = ("front", "right", "left", "back")

    if "kapa" in names:
        for face in ("front", "right", "left", "back"):
            for col in range(8):
                for row in (0, 1):
                    put(face, col, row, light if row == 0 and col % 3 == 1 else base)
                put(face, col, 2, dark if col % 2 == 0 else _shade(cloth, 0.8))
        for col in range(8):
            for row in range(8):
                edge = col in (0, 7) or row in (0, 7)
                put("top", col, row, base if edge else light if (col + row) % 3 == 0 else base)

    if "kruna" in names:
        g_d, g_m, g_l = (176, 120, 14, 255), (245, 190, 40, 255), (255, 232, 120, 255)
        gems = {"front": (220, 30, 50, 255), "back": (220, 30, 50, 255),
                "right": (40, 120, 230, 255), "left": (40, 120, 230, 255)}
        spikes = (0, 3, 4, 7)
        for face in ("front", "right", "left", "back"):
            for col in range(8):
                if col in spikes:
                    put(face, col, 0, g_l)
                if col not in (2, 5):
                    put(face, col, 1, g_m if col in spikes else g_d)
                put(face, col, 2, g_m)
            put(face, 3, 2, gems[face])
            put(face, 4, 2, gems[face])

    if "maska" in names:
        for col in range(8):
            put("front", col, 5, base)
            put("front", col, 6, light if col in (2, 5) else base)
            put("front", col, 7, dark)
        for face in ("right", "left"):
            for col in side_cols(face, 3):
                for row in (5, 6, 7):
                    put(face, col, row, dark if row == 7 else base)
            for col in range(8):
                put(face, col, 5, dark if col not in side_cols(face, 3) else base)
        for col in range(8):
            put("back", col, 5, dark)

    if "naocare" in names:
        fr, lens, shine = (18, 18, 22, 255), (34, 36, 48, 255), (120, 130, 160, 255)
        for col in range(8):
            put("front", col, 3, fr)
            put("front", col, 4, lens if col in (1, 2, 5, 6) else fr)
        for col in (1, 2, 5, 6):
            put("front", col, 5, fr)
        put("front", 1, 4, shine)
        put("front", 5, 4, shine)
        for face in ("right", "left"):
            for col in side_cols(face, 6):
                put(face, col, 3, fr)

    if "usi_macka" in names:
        for c0, tip in ((0, 1), (5, 6)):
            put("front", tip, 0, hair)
            for col in range(c0, c0 + 3):
                put("front", col, 1, pink if col == tip else hair)
            for col in range(c0, c0 + 3):
                put("top", col, 7, hair_d)
                put("top", col, 6, hair if col == tip else None)
        put("right", 7, 0, hair_d); put("right", 7, 1, hair_d)
        put("left", 0, 0, hair_d); put("left", 0, 1, hair_d)

    if "usi_mis" in names:
        g, gd = (70, 70, 78, 255), (45, 45, 52, 255)
        for c0 in (0, 5):
            for col in range(c0, c0 + 3):
                put("front", col, 0, gd if col != c0 + 1 else g)
                put("front", col, 1, pink if col == c0 + 1 else g)
                put("front", col, 2, gd if col != c0 + 1 else None)
                put("top", col, 7, gd)
                put("top", col, 6, g)
        put("right", 7, 0, gd); put("right", 7, 1, gd)
        put("left", 0, 0, gd); put("left", 0, 1, gd)

    if "rogovi" in names:
        r1, r2, r3 = (90, 10, 15, 255), (160, 20, 30, 255), (215, 50, 50, 255)
        for tip, inner in ((1, 2), (6, 5)):
            put("front", tip, 0, r3)
            put("front", tip, 1, r2)
            put("front", inner, 1, r1)
            put("top", tip, 7, r2)
            put("top", tip, 6, r3)
            put("top", inner, 7, r1)

    if "aureola" in names:
        g1, g2 = (255, 225, 90, 255), (255, 245, 170, 255)
        for i in range(1, 7):
            for col, row in ((i, 1), (i, 6), (1, i), (6, i)):
                put("top", col, row, g2 if (col + row) % 3 == 0 else g1)

    if "slusalice" in names:
        bd, cup, acc = (30, 30, 36, 255), (55, 55, 64, 255), (80, 200, 255, 255)
        for col in range(8):
            put("top", col, 3, bd)
            put("top", col, 4, bd)
        for face in ("right", "left"):
            for row in range(0, 3):
                put(face, 3, row, bd)
                put(face, 4, row, bd)
            for col in range(2, 6):
                for row in range(3, 7):
                    edge = col in (2, 5) or row in (3, 6)
                    put(face, col, row, cup if edge else acc)

    if "bandana" in names:
        rd, rdd, wh = (200, 30, 40, 255), (140, 15, 25, 255), (245, 245, 245, 255)
        for face in four:
            for col in range(8):
                put(face, col, 0, rd)
                put(face, col, 1, wh if (col + (face == "back")) % 3 == 1 else rd)
                put(face, col, 2, rdd)
        for col in range(8):
            for row in range(8):
                put("top", col, row, wh if (col * 3 + row) % 5 == 0 else rd)
        for row in (3, 4, 5):
            put("back", 3, row, rd)
            put("back", 4, row, rdd if row == 5 else rd)

    if "ninja" in names:
        nb, nm = (25, 25, 30, 255), (190, 190, 200, 255)
        for face in four:
            for col in range(8):
                put(face, col, 2, nb)
        put("front", 3, 2, nm); put("front", 4, 2, nm)
        for row in (3, 4, 5, 6):
            put("back", 3, row, nb)
        for row in (3, 4, 5):
            put("back", 5, row, nb)

    if "brkovi" in names:
        for col in range(1, 7):
            put("front", col, 5, hair_d)
        put("front", 1, 6, hair_d)
        put("front", 6, 6, hair_d)

    if "brada" in names:
        for col in range(8):
            if col not in (3, 4):
                put("front", col, 5, hair)
            put("front", col, 6, hair_d if col in (3, 4) else hair)
            put("front", col, 7, hair_l if col % 3 == 0 else hair)
        for face in ("right", "left"):
            for col in side_cols(face, 3):
                for row in (4, 5, 6, 7):
                    put(face, col, row, hair_d if row == 4 else hair)

    if "povez" in names:
        pb = (18, 18, 20, 255)
        for col in range(8):
            put("front", col, 2 if col > 3 else 3, pb)
        for col in (1, 2):
            for row in (3, 4, 5):
                put("front", col, row, pb)
        for face in ("right", "left"):
            for col in range(8):
                put(face, col, 2, pb)
        for col in range(8):
            put("back", col, 2, pb)

    if "monokl" in names:
        gl, gld = (240, 195, 60, 255), (180, 135, 25, 255)
        for col in (5, 6):
            put("front", col, 2, gl)
            put("front", col, 5, gld)
        for row in (3, 4):
            put("front", 4, row, gl)
            put("front", 7, row, gld)
        put("front", 7, 6, gld)
        put("front", 7, 7, gl)

    if "cvijet" in names:
        pt, ct, lf = (255, 120, 170, 255), (255, 215, 60, 255), (70, 160, 70, 255)
        for col, row in ((3, 1), (2, 2), (4, 2), (3, 3)):
            put("left", col, row, pt)
        put("left", 3, 2, ct)
        put("left", 4, 3, lf)
        put("left", 5, 4, lf)

    if "rumenilo" in names:
        put("front", 1, 5, pink)
        put("front", 6, 5, pink)
        put("front", 0, 5, pink_d)
        put("front", 7, 5, pink_d)
    return im


def cosmetic_head(im, size=96):
    return skin_head(im, size)


def active_cosmetics(cfg):
    valid = {n for n, _, _ in COSMETICS}
    return [n for n in (cfg.get("offline_cosmetics") or []) if n in valid]


def prem_base_id(acc_id):
    """Lokalna kopija originalnog premium skina (bez kozmetike) za dati nalog."""
    import hashlib
    return "_prembase_" + hashlib.sha1(str(acc_id).encode()).hexdigest()[:12]


def skin_jvm_args(cfg, name, launch_uuid, status=None):
    """Java argumenti koji ubace aktivni offline skin i plašt u igru. Vrati [] ako nema ni jednog."""
    import base64
    global _SKIN_SERVER
    if cfg.get("account"):
        return []
    sid, cid = cfg.get("offline_skin"), cfg.get("offline_cape")
    has_skin = bool(sid) and skin_path(sid).exists()
    has_cape = bool(cid) and cape_path(cid).exists()
    cosm = active_cosmetics(cfg)
    if not (has_skin or has_cape or cosm):
        return []
    item = next((s for s in skins_load() if s["id"] == sid), {}) if has_skin else {}
    if status:
        status("Pripremam skin i plašt…" if has_skin and has_cape else ("Pripremam skin…" if has_skin else "Pripremam plašt…"))
    jar = ensure_authlib_injector()
    if _SKIN_SERVER is None:
        _SKIN_SERVER = SkinServer()
    skin_png = skin_path(sid).read_bytes() if has_skin else None
    if cosm:
        import io
        try:
            base = Image.open(skin_path(sid)).convert("RGBA") if has_skin else default_skin()
            buf = io.BytesIO()
            apply_cosmetics(base, cosm).save(buf, "PNG")
            skin_png = buf.getvalue()
        except Exception:
            pass
    _SKIN_SERVER.set_player(name, launch_uuid, skin_png,
                            item.get("model", "classic"), cape_path(cid).read_bytes() if has_cape else None)
    meta = base64.b64encode(json.dumps(_SKIN_SERVER.metadata()).encode()).decode()
    return [f"-javaagent:{jar}={_SKIN_SERVER.url}",
            "-Dauthlibinjector.side=client",
            "-Dauthlibinjector.noShowServerName",
            f"-Dauthlibinjector.yggdrasil.prefetched={meta}"]


# ---------- Premium (Microsoft) skin i plašt ----------
MC_API = "https://api.minecraftservices.com/minecraft/profile"
PREM_SKIN_ID = "_premium"
PREM_STATE = {"id": None}   # čiji je skin trenutno u _premium.png


def _mc_request(method, url, token, body=None, headers=None, timeout=25):
    h = {"User-Agent": USER_AGENT, "Accept": "application/json", "Authorization": "Bearer " + token}
    h.update(headers or {})
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw) if raw else {}
        except Exception:
            return e.code, {}
    except urllib.error.URLError:
        raise MSAuthError("Nema interneta ili Minecraft server ne odgovara.")


def _mc_check(st, d, what):
    if st == 401:
        raise MSAuthError("Microsoft sesija je istekla, prijavi se ponovo.")
    if st == 429:
        raise MSAuthError("Previše zahtjeva, sačekaj minut pa probaj opet.")
    if st not in (200, 204):
        raise MSAuthError(f"{what} nije uspjelo ({d.get('errorMessage') or d.get('error') or st}).")


def mc_profile_full(token):
    st, d = _mc_request("GET", MC_API, token)
    if st == 404:
        raise MSAuthError("Ovaj nalog nema kupljen Minecraft: Java Edition.")
    _mc_check(st, d, "Učitavanje profila")
    return d


def mc_upload_skin(token, png_bytes, slim=False):
    """Postavi skin direktno na Microsoft/Minecraft nalog (vidi se svima)."""
    boundary = "----felyx" + uuid.uuid4().hex
    body = b"".join([
        (f"--{boundary}\r\nContent-Disposition: form-data; name=\"variant\"\r\n\r\n"
         f"{'slim' if slim else 'classic'}\r\n").encode(),
        (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"skin.png\"\r\n"
         "Content-Type: image/png\r\n\r\n").encode(),
        png_bytes,
        f"\r\n--{boundary}--\r\n".encode()])
    st, d = _mc_request("POST", MC_API + "/skins", token, body,
                        {"Content-Type": f"multipart/form-data; boundary={boundary}"})
    _mc_check(st, d, "Postavljanje skina")
    return d


def mc_set_cape(token, cape_id):
    """Uključi jedan od plašteva koje nalog ima, ili ga skini (cape_id=None)."""
    if cape_id:
        st, d = _mc_request("PUT", MC_API + "/capes/active", token, json.dumps({"capeId": cape_id}).encode(),
                            {"Content-Type": "application/json"})
    else:
        st, d = _mc_request("DELETE", MC_API + "/capes/active", token)
    _mc_check(st, d, "Promjena plašta")
    return d


def premium_sync(profile):
    """Skine aktivni skin i sve plašteve sa naloga u lokalne fajlove (za 3D pregled)."""
    info = {"name": profile.get("name", ""), "slim": False, "capes": [], "active_cape": None, "has_skin": False,
            "url": None}
    SKINS_DIR.mkdir(parents=True, exist_ok=True)
    CAPES_DIR.mkdir(parents=True, exist_ok=True)
    skin = next((x for x in profile.get("skins", []) if x.get("state") == "ACTIVE"), None)
    if skin and skin.get("url"):
        info["slim"] = str(skin.get("variant", "")).upper() == "SLIM"
        info["url"] = skin.get("url")
        try:
            shutil.copyfile(fetch_image(skin["url"]), skin_path(PREM_SKIN_ID))
            info["has_skin"] = True
            PREM_STATE["id"] = profile.get("id")
        except Exception:
            pass
    for c in profile.get("capes", []):
        local = "_mc_" + c["id"]
        try:
            im = Image.open(fetch_image(c["url"])).convert("RGBA")
            w, h = im.size
            if (w, h) != (64, 32):
                im = im.resize((64, 32), Image.NEAREST) if w == h * 2 else im.crop((0, 0, 64, 32))
            im.save(cape_path(local), "PNG")
        except Exception:
            continue
        info["capes"].append({"id": local, "mc_id": c["id"], "name": c.get("alias") or "Plašt"})
        if c.get("state") == "ACTIVE":
            info["active_cape"] = local
    return info


class SkinPage(ctk.CTkFrame):
    """Skinovi i plaštevi za offline igrače: dodaj PNG, gledaj lika u 3D kako hoda, odaberi aktivni."""

    PREVIEW_W, PREVIEW_H = 400, 400

    def __init__(self, master, app: Launcher):
        super().__init__(master, fg_color=BG, corner_radius=0)
        self.app = app
        self.items = skins_load()
        self.capes = capes_load()
        self.mode = "skins"
        self.sel = None
        self.sel_cape = None
        self._tile_imgs = []
        self._model = None
        self._model_key = None
        self._yaw = 0.6
        self._drag = None
        self._spin_pause = 0.0
        self._t0 = self._last = time.perf_counter()
        self._photo = None
        self._bg = None
        self.prem = None            # podaci sa Microsoft naloga (skin, plaštevi)
        self._fade_tiles = True
        self._tile_n = 0
        self._prem_loading = False
        self._prem_busy = False

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=24, pady=(24, 4))
        ctk.CTkLabel(head, text="Skin", font=font(26, True), text_color=TEXT).pack(side="left")
        self.add_btn = accent_button(head, "＋  Dodaj skin", self._add, height=38, size=14)
        self.add_btn.pack(side="right")
        self.sub_lbl = ctk.CTkLabel(self, text="Za offline igrače · skin i plašt se vide u igri", font=font(13),
                                    text_color=MUTED)
        self.sub_lbl.pack(anchor="w", padx=24, pady=(0, 12))

        self.banner = ctk.CTkFrame(self, fg_color=ACCENT_DARK, corner_radius=14, border_width=1, border_color=ACCENT)
        self.banner_lbl = ctk.CTkLabel(self.banner, text="", font=font(12), text_color=ACCENT_LIGHT,
                                       wraplength=760, justify="left")
        self.banner_lbl.pack(anchor="w", padx=16, pady=10)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=(0, 24))
        self.body = body
        body.grid_columnconfigure(0, weight=0)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # --- pregled (3D) ---
        pv = card(body)
        pv.grid(row=0, column=0, sticky="nsw", padx=(0, 16))
        ph = ctk.CTkFrame(pv, fg_color="transparent")
        ph.pack(fill="x", padx=18, pady=(16, 8))
        ctk.CTkLabel(ph, text="PREGLED", font=font(12, True), text_color=ACCENT).pack(side="left")
        ctk.CTkLabel(ph, text="povuci mišem da okreneš", font=font(11), text_color=MUTED).pack(side="right")
        try:
            sc = float(self._get_widget_scaling())
        except Exception:
            sc = 1.0
        self._pw, self._ph = int(self.PREVIEW_W * sc), int(self.PREVIEW_H * sc)
        self.preview = tkinter.Canvas(pv, width=self._pw, height=self._ph, bg=PANEL, highlightthickness=0, bd=0,
                                      cursor="fleur")
        self.preview.pack(padx=18)
        self._img_id = self.preview.create_image(0, 0, anchor="nw")
        self._msg_id = self.preview.create_text(self._pw // 2, int(self._ph * 0.93), text="", fill=MUTED,
                                                font=("Segoe UI", 10))
        self.preview.bind("<ButtonPress-1>", self._drag_start)
        self.preview.bind("<B1-Motion>", self._drag_move)
        self.preview.bind("<ButtonRelease-1>", self._drag_end)

        self.sel_name = ctk.CTkEntry(pv, height=36, corner_radius=R, fg_color=PANEL_2, border_color=BORDER,
                                     text_color=TEXT, font=font(14, True), placeholder_text="Ime")
        self.sel_name.pack(fill="x", padx=18, pady=(14, 8))
        self.sel_name.bind("<Return>", lambda e: self._rename())
        self.sel_name.bind("<Control-a>", lambda e: (self.sel_name.select_range(0, "end"), self.sel_name.icursor("end"), "break")[-1])
        self.sel_name.bind("<FocusOut>", lambda e: self._rename())
        self.model = ctk.CTkSegmentedButton(pv, values=["Classic", "Slim"], command=self._set_model, height=34,
                                            selected_color=SEG_SEL, selected_hover_color=SEG_SEL_HOVER,
                                            unselected_color=PANEL_2, unselected_hover_color=BORDER,
                                            fg_color=PANEL_2, text_color=TEXT, font=font(13, True))
        self.model.pack(fill="x", padx=18, pady=(0, 10))
        self.ctrl_row = row = ctk.CTkFrame(pv, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(0, 18))
        self.use_btn = accent_button(row, "✓  Koristi ovaj skin", self._use, height=38)
        self.use_btn.pack(side="left", fill="x", expand=True)
        self.del_btn = ghost_button(row, "🗑", self._delete, height=38, width=44)
        self.del_btn.pack(side="left", padx=(8, 0))

        # --- biblioteka ---
        lib = card(body)
        lib.grid(row=0, column=1, sticky="nsew")
        top = ctk.CTkFrame(lib, fg_color="transparent")
        top.pack(fill="x", padx=18, pady=(16, 8))
        self.tabs = ctk.CTkSegmentedButton(top, values=["Skinovi", "Plaštevi", "Kozmetika"], command=self._set_mode, height=32,
                                           selected_color=SEG_SEL, selected_hover_color=SEG_SEL_HOVER,
                                           unselected_color=PANEL_2, unselected_hover_color=BORDER,
                                           fg_color=PANEL_2, text_color=TEXT, font=font(13, True))
        self.tabs.set("Skinovi")
        self.tabs.pack(side="left")
        self.count = ctk.CTkLabel(top, text="", font=font(12), text_color=MUTED)
        self.count.pack(side="right")
        self.grid_box = ctk.CTkScrollableFrame(lib, fg_color="transparent", corner_radius=0,
                                               scrollbar_button_color=BORDER, scrollbar_button_hover_color=ACCENT_DARK)
        self.grid_box.pack(fill="both", expand=True, padx=(10, 6), pady=(0, 12))
        self.grid_box.grid_columnconfigure((0, 1, 2), weight=1, uniform="t")

        self.after(400, self._anim)

    # ----- podaci -----
    def _premium(self):
        return bool(self.app.cfg.get("account"))

    def _prem_ready(self):
        return self._premium() and self.prem is not None

    def _active_id(self):
        if self._premium():
            return PREM_SKIN_ID if self._prem_ready() and self.prem.get("has_skin") else None
        return self.app.cfg.get("offline_skin")

    def _active_cape(self):
        if self._premium():
            return self.prem["active_cape"] if self._prem_ready() else None
        return self.app.cfg.get("offline_cape")

    def _find(self, sid):
        if sid == PREM_SKIN_ID:
            if self._prem_ready() and self.prem.get("has_skin"):
                return {"id": PREM_SKIN_ID, "name": f"{self.prem['name']} (nalog)",
                        "model": "slim" if self.prem["slim"] else "classic"}
            return None
        return next((s for s in self.items if s["id"] == sid), None)

    def _cape_list(self):
        if self._premium():
            return self.prem["capes"] if self._prem_ready() else []
        return self.capes

    def _find_cape(self, cid):
        return next((c for c in self._cape_list() if c["id"] == cid), None)

    def _load_premium(self):
        """Učita pravi skin i plašteve sa Microsoft naloga (u pozadini)."""
        if self._prem_loading:
            return
        self._prem_loading = True
        acc_id = self.app.cfg["account"]["id"]

        def work():
            try:
                info, err = premium_sync(mc_profile_full(self.app.mc_token())), None
            except MSAuthError as e:
                info, err = None, str(e)
            except Exception as e:
                info, err = None, f"Neočekivana greška: {e.__class__.__name__}"
            self.app.ui(done, info, err)

        def done(info, err):
            self._prem_loading = False
            acc = self.app.cfg.get("account")
            if not acc or acc["id"] != acc_id:
                return
            if info:
                info["for"] = acc_id
                self.prem = info
                self._model_key = None
                self.sel = PREM_SKIN_ID if info.get("has_skin") else self.sel
                if self.mode == "capes":
                    self.sel_cape = info["active_cape"]
                self.app.refresh_avatar()
            else:
                self.app.set_status(f"Ne mogu učitati skin sa naloga: {err}", "#f87171")
            self._draw_tiles()
            self._draw_preview()
        threading.Thread(target=work, daemon=True).start()

    # ----- kozmetika na premium nalogu (nacrta se na skin i ode na nalog) -----
    def _pc_state(self):
        acc = self.app.cfg.get("account")
        if not acc:
            return {}
        st = (self.app.cfg.get("prem_cosmetics") or {}).get(acc["id"]) or {}
        # ako je skin promijenjen negdje drugo (npr. minecraft.net), stara kozmetika više ne važi
        if st and self._prem_ready() and st.get("url") != self.prem.get("url"):
            return {}
        return st

    def _pc_save(self, st):
        acc_id = self.app.cfg["account"]["id"]
        allst = dict(self.app.cfg.get("prem_cosmetics") or {})
        if st:
            allst[acc_id] = st
        else:
            allst.pop(acc_id, None)
        self.app.cfg["prem_cosmetics"] = allst
        save_config(self.app.cfg)

    def _pc_on(self):
        valid = {n for n, _, _ in COSMETICS}
        return [n for n in (self._pc_state().get("on") or []) if n in valid]

    def _cosm_on(self):
        return self._pc_on() if self._premium() else active_cosmetics(self.app.cfg)

    def _pc_base(self):
        """Original skina bez kozmetike: (slika, slim). Ako nema spremljenog, trenutni skin sa naloga je original."""
        acc_id = self.app.cfg["account"]["id"]
        bp = skin_path(prem_base_id(acc_id))
        st = self._pc_state()
        try:
            if st and bp.exists():
                return Image.open(bp).convert("RGBA"), bool(st.get("slim"))
            return Image.open(skin_path(PREM_SKIN_ID)).convert("RGBA"), bool(self.prem.get("slim"))
        except Exception:
            return default_skin(), False

    def _pc_upload(self, on, base=None, slim=None, ok_msg=None):
        """Nacrtaj kozmetiku na original i pošalji na nalog."""
        import io
        if self._prem_busy or not self._prem_ready():
            return
        if base is None:
            base, slim = self._pc_base()
        acc_id = self.app.cfg["account"]["id"]
        if on:
            SKINS_DIR.mkdir(parents=True, exist_ok=True)
            try:
                base.save(skin_path(prem_base_id(acc_id)), "PNG")
            except Exception:
                self.app.set_status("Ne mogu sačuvati original skina.", "#f87171")
                return
        buf = io.BytesIO()
        (apply_cosmetics(base, on) if on else base).save(buf, "PNG")
        png = buf.getvalue()

        def after(info):
            self._pc_save({"on": list(on), "url": info.get("url"), "slim": bool(slim)} if on else {})

        if ok_msg is None:
            ok_msg = ("Kozmetika postavljena na nalog ✓ (svi je vide)" if on
                      else "Kozmetika skinuta, vraćen originalni skin ✓")
        self._prem_run(lambda tok: mc_upload_skin(tok, png, bool(slim)), ok_msg, after)

    def _use_premium(self):
        """Pošalji izabrani skin ili plašt na Microsoft nalog."""
        if self._prem_busy or not self._prem_ready():
            return
        if self.mode == "capes":
            if self.sel_cape == self._active_cape():
                return
            c = self._find_cape(self.sel_cape)
            mc_id = c["mc_id"] if c else None
            job = lambda tok: mc_set_cape(tok, mc_id)
            ok_msg = "Plašt postavljen na nalog ✓" if c else "Plašt skinut sa naloga ✓"
        else:
            s = self._find(self.sel)
            if not s or s["id"] == PREM_SKIN_ID:
                return
            try:
                png = skin_path(s["id"]).read_bytes()
            except Exception:
                self.app.set_status("Ne mogu pročitati fajl skina.", "#f87171")
                return
            slim = s.get("model") == "slim"
            on = self._pc_on()
            if on:
                # novi skin, ali kozmetika ostaje: on postaje novi original
                try:
                    base = Image.open(skin_path(s["id"])).convert("RGBA")
                except Exception:
                    self.app.set_status("Ne mogu pročitati fajl skina.", "#f87171")
                    return
                return self._pc_upload(on, base, slim, "Skin (s kozmetikom) postavljen na nalog ✓ (svi ga vide)")
            job = lambda tok: mc_upload_skin(tok, png, slim)
            ok_msg = "Skin postavljen na Microsoft nalog ✓ (svi ga vide)"
        self._prem_run(job, ok_msg, lambda info: self._pc_save({}) if self.mode == "skins" else None)

    def _prem_run(self, job, ok_msg, after=None):
        acc_id = self.app.cfg["account"]["id"]
        self._prem_busy = True
        self.use_btn.configure(text="Šaljem na nalog…", state="disabled")
        self.app.set_status("Šaljem na Microsoft nalog…", ACCENT_LIGHT)

        def work():
            try:
                tok = self.app.mc_token()
                prof = job(tok)
                if not isinstance(prof, dict) or "skins" not in prof:
                    prof = mc_profile_full(tok)
                info, err = premium_sync(prof), None
            except MSAuthError as e:
                info, err = None, str(e)
            except Exception as e:
                info, err = None, f"Neočekivana greška: {e.__class__.__name__}"
            self.app.ui(done, info, err)

        def done(info, err):
            self._prem_busy = False
            acc = self.app.cfg.get("account")
            if not acc or acc["id"] != acc_id:
                return
            if info:
                info["for"] = acc_id
                self.prem = info
                self._model_key = None
                if after:
                    try:
                        after(info)
                    except Exception:
                        pass
                if self.mode == "skins":
                    self.sel = PREM_SKIN_ID
                self.app.set_status(ok_msg, ACCENT_LIGHT)
                self.app.refresh_avatar()
            else:
                self.app.set_status(err, "#f87171")
            self._draw_tiles()
            self._draw_preview()
        threading.Thread(target=work, daemon=True).start()

    def refresh(self):
        self._fade_tiles = True
        self.items = skins_load()
        self.capes = capes_load()
        if self._active_cape() and not self._find_cape(self._active_cape()):
            self.app.cfg["offline_cape"] = None
            save_config(self.app.cfg)
        if self._premium():
            acc = self.app.cfg["account"]
            if self.prem is None or self.prem.get("for") != acc["id"]:
                self.prem = None
                self._load_premium()
            self.banner_lbl.configure(text=f"✓  Premium nalog: {acc['name']}. Skin, plašt i kozmetika koje postaviš ovdje idu "
                                           "direktno na tvoj Microsoft nalog i svi ih vide. Ime se mijenja samo na minecraft.net.")
            self.banner.pack(fill="x", padx=24, pady=(0, 12), before=self.body)
            self.sub_lbl.configure(text="Premium · tvoj pravi skin i plašt sa Microsoft naloga")
            self.tabs.configure(values=["Skinovi", "Plaštevi", "Kozmetika"])
        else:
            self.prem = None
            self.banner.pack_forget()
            self.sub_lbl.configure(text="Za offline igrače · skin i plašt se vide u igri")
            self.tabs.configure(values=["Skinovi", "Plaštevi", "Kozmetika"])
        if not self._find(self.sel):
            self.sel = self._active_id() if self._find(self._active_id()) else (self.items[0]["id"] if self.items else None)
        if self.sel_cape is not None and not self._find_cape(self.sel_cape):
            self.sel_cape = self._active_cape()
        self._draw_tiles()
        self._draw_preview()

    def _set_mode(self, value):
        self._rename()
        self.mode = {"Plaštevi": "capes", "Kozmetika": "cosmetics"}.get(value, "skins")
        self._fade_tiles = True
        self.add_btn.configure(text="＋  Dodaj plašt" if self.mode == "capes" else "＋  Dodaj skin")
        if self.mode == "capes":
            act = self._active_cape()
            lst = self._cape_list()
            self.sel_cape = act if self._find_cape(act) else (None if self._premium() else (lst[0]["id"] if lst else None))
            self._yaw = math.pi - 0.55        # okreni lika leđima da se plašt vidi
        else:
            self._yaw = 0.6
        self._spin_pause = time.perf_counter() + 1.5
        self._draw_tiles()
        self._draw_preview()

    # ----- pločice -----
    def _tile(self, i, sel, pic_img, title, sub, sub_green, on_click, fallback="?"):
        t = ctk.CTkFrame(self.grid_box, fg_color=ACCENT_DARK if sel else PANEL_2, corner_radius=16,
                         border_width=2 if sel else 1, border_color=ACCENT if sel else BORDER)
        t.grid(row=i // 3, column=i % 3, sticky="nsew", padx=6, pady=6)
        if pic_img is not None:
            pic = ctk.CTkImage(light_image=pic_img, dark_image=pic_img, size=pic_img.size)
            self._tile_imgs.append(pic)
            lbl = ctk.CTkLabel(t, text="", image=pic, height=pic_img.height + 8)
        else:
            lbl = ctk.CTkLabel(t, text=fallback, font=font(30, True), text_color=MUTED, height=136)
        lbl.pack(pady=(12, 4))
        name = ctk.CTkLabel(t, text=title[:18], font=font(13, True), text_color=TEXT)
        name.pack()
        tag = ctk.CTkLabel(t, text=sub, font=font(11, True), text_color="#4ade80" if sub_green else MUTED)
        tag.pack(pady=(0, 12))
        for w in (t, lbl, name, tag):
            w.bind("<Button-1>", lambda e: on_click())
            w.configure(cursor="hand2")
        if not sel:
            hover_glow(t, border_color=lambda c: _mix(c, ACCENT, 0.8))
        if self._fade_tiles and self._tile_n < 12:
            float_in(t, delay=self._tile_n * 40, dx=14, pad=(6, 6), manager="grid")
        self._tile_n += 1

    def _empty(self, row, icon, title, hint, btn_text):
        empty = ctk.CTkFrame(self.grid_box, fg_color=PANEL_2, corner_radius=16, border_width=1, border_color=BORDER)
        empty.grid(row=row, column=0, columnspan=3, sticky="ew", padx=6, pady=20)
        ctk.CTkLabel(empty, text=icon, font=font(40)).pack(pady=(22, 4))
        ctk.CTkLabel(empty, text=title, font=font(15, True), text_color=TEXT).pack()
        ctk.CTkLabel(empty, text=hint, font=font(12), text_color=MUTED).pack(pady=(2, 12))
        accent_button(empty, btn_text, self._add, height=36).pack(pady=(0, 22))

    def _draw_tiles(self):
        for w in self.grid_box.winfo_children():
            w.destroy()
        self._tile_imgs = []
        self._tile_n = 0
        self.after_idle(lambda: setattr(self, "_fade_tiles", False))
        self.add_btn.configure(state="disabled" if self._premium() and self.mode == "capes" else "normal")
        if self.mode == "capes":
            return self._draw_cape_tiles()
        if self.mode == "cosmetics":
            return self._draw_cosmetic_tiles()
        prem_item = self._find(PREM_SKIN_ID)
        items = ([prem_item] if prem_item else []) + self.items
        n = len(self.items)
        self.count.configure(text=f"{n} skin" + ("" if n == 1 else "ova"))
        if self._premium() and self.prem is None:
            ctk.CTkLabel(self.grid_box, text="Učitavam skin sa tvog Microsoft naloga…", font=font(13),
                         text_color=MUTED).grid(row=0, column=0, columnspan=3, pady=(20, 8))
            if not self.items:
                return
        if not items:
            return self._empty(0, "🧍", "Još nemaš nijedan skin", "Dodaj PNG 64×64 (npr. s namemc.com ili skindex.com)",
                               "＋  Dodaj skin")
        active = self._active_id()
        off = 1 if self._premium() and self.prem is None else 0
        for i, s in enumerate(items, start=off * 3):
            try:
                im = Image.open(skin_path(s["id"])).convert("RGBA")
                fig = skin_render(im, s.get("model") == "slim", "front", 4)
            except Exception:
                fig = None
            sub = "● AKTIVAN" if s["id"] == active else ("Slim" if s.get("model") == "slim" else "Classic")
            self._tile(i, s["id"] == self.sel, fig, s["name"], sub, s["id"] == active,
                       lambda sid=s["id"]: self._select(sid))

    def _draw_cape_tiles(self):
        if self._premium():
            if self.prem is None:
                self.count.configure(text="")
                ctk.CTkLabel(self.grid_box, text="Učitavam plašteve sa tvog naloga…", font=font(13),
                             text_color=MUTED).grid(row=0, column=0, columnspan=3, pady=20)
                return
            capes, active = self.prem["capes"], self.prem["active_cape"]
            self.count.configure(text=f"{len(capes)} na nalogu")
            self._tile(0, self.sel_cape is None, None, "Bez plašta", "● AKTIVAN" if not active else "", not active,
                       lambda: self._select_cape(None), fallback="∅")
            if not capes:
                ctk.CTkLabel(self.grid_box, text="Ovaj nalog nema nijedan plašt.\nPlašteve daje Mojang (eventi, Minecon, Migrator…).",
                             font=font(12), text_color=MUTED, justify="left").grid(row=1, column=0, columnspan=3, pady=16)
                return
            for i, c in enumerate(capes, start=1):
                try:
                    pic = cape_front(Image.open(cape_path(c["id"])).convert("RGBA"), 7)
                except Exception:
                    pic = None
                is_act = c["id"] == active
                self._tile(i, c["id"] == self.sel_cape, pic, c["name"], "● AKTIVAN" if is_act else "Plašt", is_act,
                           lambda cid=c["id"]: self._select_cape(cid))
            return
        n = len(self.capes)
        self.count.configure(text=f"{n} " + ("plašt" if n == 1 else "plašta" if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else "plašteva"))
        active = self._active_cape()
        self._tile(0, self.sel_cape is None, None, "Bez plašta", "● AKTIVAN" if not active else "", not active,
                   lambda: self._select_cape(None), fallback="∅")
        if not self.capes:
            return self._empty(1, "🧥", "Još nemaš nijedan plašt",
                               "Dodaj PNG 64×32 (npr. s minecraftcapes.net)", "＋  Dodaj plašt")
        for i, c in enumerate(self.capes, start=1):
            try:
                pic = cape_front(Image.open(cape_path(c["id"])).convert("RGBA"), 7)
            except Exception:
                pic = None
            is_act = c["id"] == active
            self._tile(i, c["id"] == self.sel_cape, pic, c["name"], "● AKTIVAN" if is_act else "Plašt", is_act,
                       lambda cid=c["id"]: self._select_cape(cid))

    def _cosm_base(self):
        if self._premium():
            return self._pc_base()[0] if self._prem_ready() else default_skin()
        skin = self._find(self._active_id()) or (self.items[0] if self.items else None)
        try:
            return Image.open(skin_path(skin["id"])).convert("RGBA") if skin else default_skin()
        except Exception:
            return default_skin()

    def _draw_cosmetic_tiles(self):
        if self._premium() and self.prem is None:
            self.count.configure(text="")
            ctk.CTkLabel(self.grid_box, text="Učitavam skin sa tvog Microsoft naloga…", font=font(13),
                         text_color=MUTED).grid(row=0, column=0, columnspan=3, pady=20)
            return
        on = self._cosm_on()
        self.count.configure(text=f"{len(on)} uključeno")
        base = self._cosm_base()
        try:
            none_pic = cosmetic_head(base, 96)
        except Exception:
            none_pic = None
        self._tile(0, not on, none_pic, "Bez kozmetike", "● AKTIVNO" if not on else "", not on,
                   lambda: self._toggle_cosmetic(None))
        for i, (key, title, icon) in enumerate(COSMETICS, start=1):
            try:
                pic = cosmetic_head(apply_cosmetics(base, [key]), 96)
            except Exception:
                pic = None
            is_on = key in on
            self._tile(i, is_on, pic, title, "● UKLJUČENO" if is_on else "Klikni da uključiš", is_on,
                       lambda k=key: self._toggle_cosmetic(k), fallback=icon)

    def _toggle_cosmetic(self, key):
        on = self._cosm_on()
        if key is None:
            on = []
        elif key in on:
            on.remove(key)
        else:
            on = [k for k in on if COSMETIC_SLOTS.get(k) != COSMETIC_SLOTS.get(key)] + [key]
        if self._premium():
            if self._prem_busy or not self._prem_ready() or on == self._pc_on():
                return
            if not on and not self._pc_state():
                return
            self._yaw = 0.6
            self._spin_pause = time.perf_counter() + 2.0
            return self._pc_upload(on)
        self.app.cfg["offline_cosmetics"] = on
        save_config(self.app.cfg)
        self.app.set_status("Kozmetika sačuvana ✓ (vidi se u igri)" if on else "Kozmetika skinuta", ACCENT_LIGHT)
        self._yaw = 0.6
        self._spin_pause = time.perf_counter() + 2.0
        self._draw_tiles()
        self._draw_preview()

    # ----- pregled -----
    def _set_entry(self, text, enabled):
        self.sel_name.configure(state="normal")
        self.sel_name.delete(0, "end")
        if text:
            self.sel_name.insert(0, text)
        self.sel_name.configure(state="normal" if enabled else "disabled")

    def _draw_preview(self):
        msg = ""
        if self.mode == "cosmetics":
            self.model.pack_forget()
            on = self._cosm_on()
            names = [t for k, t, _ in COSMETICS if k in on]
            self._set_entry(", ".join(names) if names else "Bez kozmetike", False)
            self.use_btn.configure(text="✕  Skini svu kozmetiku" if on else "● Bez kozmetike",
                                   state="normal" if on and not self._prem_busy else "disabled")
            self.del_btn.configure(state="disabled")
            skin = self._find(self._active_id()) or (self.items[0] if self.items else None)
            cape_id = self._active_cape() if self._find_cape(self._active_cape()) else None
            self._load_model(skin, cape_id)
            self.preview.itemconfigure(self._msg_id, text="Stvari na istom dijelu glave se zamjenjuju")
            self._render_frame(time.perf_counter() - self._t0)
            return
        if self.mode == "capes":
            self.model.pack_forget()
            c = self._find_cape(self.sel_cape)
            self._set_entry(c["name"] if c else "Bez plašta", bool(c) and not self._premium())
            active = self._active_cape()
            if self.sel_cape == active:
                txt = "● Aktivni plašt" if c else "● Bez plašta"
            else:
                txt = "✓  Koristi ovaj plašt" if c else "✕  Skini plašt"
            self.use_btn.configure(text=txt, state="normal")
            self.del_btn.configure(state="normal" if c and not self._premium() else "disabled")
            if self._premium():
                self.use_btn.configure(text=txt.replace("Koristi ovaj plašt", "Postavi na nalog"),
                                       state="normal" if self._prem_ready() else "disabled")
            skin = self._find(self._active_id()) or (self.items[0] if self.items and not self._premium() else None)
            cape_id = c["id"] if c else None
            if self._premium() and self.prem is None:
                msg = "Učitavam sa naloga…"
            elif not self._cape_list() and not self._premium():
                msg = "Dodaj plašt da ga vidiš na liku"
        else:
            if not self.model.winfo_ismapped():
                self.model.pack(fill="x", padx=18, pady=(0, 10), before=self.ctrl_row)
            s = self._find(self.sel)
            for w in (self.model, self.use_btn, self.del_btn):
                w.configure(state="normal" if s else "disabled")
            self._set_entry(s["name"] if s else "", bool(s))
            self.model.set("Slim" if s and s.get("model") == "slim" else "Classic")
            is_active = bool(s) and s["id"] == self._active_id()
            self.use_btn.configure(text="● Aktivni skin" if is_active else "✓  Koristi ovaj skin")
            skin = s
            cape_id = self._active_cape() if self._find_cape(self._active_cape()) else None
            if self._premium() and s:
                if s["id"] == PREM_SKIN_ID:
                    self.use_btn.configure(text="● Tvoj trenutni skin")
                    for w in (self.model, self.use_btn, self.del_btn):
                        w.configure(state="disabled")
                    self._set_entry(s["name"], False)
                else:
                    self.use_btn.configure(text="⬆  Postavi na Microsoft nalog",
                                           state="normal" if self._prem_ready() else "disabled")
            if not s:
                msg = "Učitavam skin sa naloga…" if self._premium() and self.prem is None else "Dodaj skin da ga vidiš ovdje"
        self._load_model(skin, cape_id)
        self.preview.itemconfigure(self._msg_id, text=msg)
        self._render_frame(time.perf_counter() - self._t0)

    def _load_model(self, skin, cape_id):
        slim = bool(skin) and skin.get("model") == "slim"
        cosm = () if self._premium() else tuple(active_cosmetics(self.app.cfg))
        key = (skin["id"] if skin else None, slim, cape_id, cosm)
        if key == self._model_key and self._model is not None:
            return
        try:
            im = Image.open(skin_path(skin["id"])).convert("RGBA") if skin else default_skin()
        except Exception:
            im = default_skin()
        if cosm:
            try:
                im = apply_cosmetics(im, cosm)
            except Exception:
                pass
        cape = None
        if cape_id:
            try:
                cape = Image.open(cape_path(cape_id)).convert("RGBA")
            except Exception:
                cape = None
        try:
            self._model = SkinModel3D(im, slim, cape)
        except Exception:
            self._model = None
        self._model_key = key

    # ----- 3D animacija -----
    def _drag_start(self, e):
        self._drag = e.x

    def _drag_move(self, e):
        if self._drag is None:
            self._drag = e.x
        self._yaw += (e.x - self._drag) * 0.012
        self._drag = e.x
        self._spin_pause = time.perf_counter() + 2.5
        self._render_frame(time.perf_counter() - self._t0)

    def _drag_end(self, e):
        self._drag = None
        self._spin_pause = time.perf_counter() + 2.5

    def _anim(self):
        delay = 250
        try:
            if self.winfo_ismapped() and self._model is not None:
                now = time.perf_counter()
                dt = min(0.1, now - self._last)
                self._last = now
                if self._drag is None and now > self._spin_pause:
                    self._yaw += dt * 0.6
                self._render_frame(now - self._t0)
                delay = 33
            else:
                self._last = time.perf_counter()
        except Exception:
            delay = 250
        try:
            self.after(delay, self._anim)
        except Exception:
            pass

    def _geom(self):
        W, H = self._pw, self._ph
        s = H * 0.56 / 32
        return W, H, s, W / 2, H * 0.47

    def _make_bg(self):
        from PIL import ImageDraw
        W, H, s, cx, cy = self._geom()
        bg = skin_stage([], W, H)
        fy = cy + 16 * s * math.cos(SkinModel3D.PITCH) + s * 0.6
        sh = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sh).ellipse((cx - 6 * s, fy - 1.8 * s, cx + 6 * s, fy + 1.8 * s), fill=120)
        sh = sh.filter(ImageFilter.GaussianBlur(max(2, int(s * 1.2))))
        return Image.composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)), bg, sh)

    def _render_frame(self, t):
        from PIL import ImageTk
        W, H, s, cx, cy = self._geom()
        if self._bg is None or self._bg.size != (W, H):
            self._bg = self._make_bg()
        frame = self._bg.copy()
        if self._model is not None:
            try:
                self._model.render(frame, self._yaw, t, s, cx, cy)
            except Exception:
                pass
        frame = frame.convert("RGB")
        if self._photo is None:
            self._photo = ImageTk.PhotoImage(frame)
            self.preview.itemconfigure(self._img_id, image=self._photo)
        else:
            self._photo.paste(frame)

    # ----- akcije -----
    def _select(self, sid):
        self._rename()
        self.sel = sid
        self._draw_tiles()
        self._draw_preview()

    def _select_cape(self, cid):
        self._rename()
        self.sel_cape = cid
        self._yaw = math.pi - 0.55
        self._spin_pause = time.perf_counter() + 1.5
        self._draw_tiles()
        self._draw_preview()

    def _add(self):
        if self.mode == "capes":
            if self._premium():
                return
            return self._add_cape()
        from tkinter import filedialog
        paths = filedialog.askopenfilenames(title="Izaberi skin (PNG)", filetypes=[("PNG skin", "*.png"), ("Svi fajlovi", "*.*")])
        added = None
        for p in paths or ():
            im, err = skin_validate(p)
            if err:
                self.app.set_status(f"{Path(p).name}: {err}", "#f87171")
                continue
            sid = uuid.uuid4().hex[:12]
            SKINS_DIR.mkdir(parents=True, exist_ok=True)
            im.save(skin_path(sid), "PNG")
            self.items.append({"id": sid, "name": Path(p).stem[:24] or "Skin",
                               "model": "slim" if skin_guess_slim(im) else "classic", "added": int(time.time())})
            added = sid
        if not added:
            return
        skins_save(self.items)
        if not self._find(self._active_id()):
            self._activate(added)
        self.sel = added
        self.app.set_status("Skin dodan ✓", ACCENT_LIGHT)
        self._draw_tiles()
        self._draw_preview()

    def _add_cape(self):
        from tkinter import filedialog
        paths = filedialog.askopenfilenames(title="Izaberi plašt (PNG)", filetypes=[("PNG plašt", "*.png"), ("Svi fajlovi", "*.*")])
        added = None
        for p in paths or ():
            im, err = cape_validate(p)
            if err:
                self.app.set_status(f"{Path(p).name}: {err}", "#f87171")
                continue
            cid = uuid.uuid4().hex[:12]
            CAPES_DIR.mkdir(parents=True, exist_ok=True)
            im.save(cape_path(cid), "PNG")
            self.capes.append({"id": cid, "name": Path(p).stem[:24] or "Plašt", "added": int(time.time())})
            added = cid
        if not added:
            return
        capes_save(self.capes)
        if not self._find_cape(self._active_cape()):
            self.app.cfg["offline_cape"] = added
            save_config(self.app.cfg)
        self.sel_cape = added
        self.app.set_status("Plašt dodan ✓", ACCENT_LIGHT)
        self._draw_tiles()
        self._draw_preview()

    def _rename(self):
        if self.mode == "cosmetics":
            return
        new = self.sel_name.get().strip()[:24]
        if self.mode == "capes":
            c = self._find_cape(self.sel_cape)
            if c and new and new != c["name"]:
                c["name"] = new
                capes_save(self.capes)
                self._draw_tiles()
            return
        s = self._find(self.sel)
        if s and s["id"] == PREM_SKIN_ID:
            return
        if s and new and new != s["name"]:
            s["name"] = new
            skins_save(self.items)
            self._draw_tiles()

    def _set_model(self, value):
        s = self._find(self.sel)
        if not s or s["id"] == PREM_SKIN_ID:
            return
        s["model"] = "slim" if value == "Slim" else "classic"
        skins_save(self.items)
        self._draw_tiles()
        self._draw_preview()

    def _activate(self, sid):
        if sid == PREM_SKIN_ID:
            return
        self.app.cfg["offline_skin"] = sid
        save_config(self.app.cfg)
        self.app.refresh_avatar()

    def _use(self):
        if self.mode == "cosmetics":
            return self._toggle_cosmetic(None)
        if self._premium():
            return self._use_premium()
        if self.mode == "capes":
            self.app.cfg["offline_cape"] = self.sel_cape
            save_config(self.app.cfg)
            self.app.set_status("Plašt postavljen ✓" if self.sel_cape else "Plašt skinut", ACCENT_LIGHT)
            self._draw_tiles()
            self._draw_preview()
            return
        if not self.sel:
            return
        self._activate(self.sel)
        self.app.set_status("Skin postavljen kao aktivni ✓", ACCENT_LIGHT)
        self._draw_tiles()
        self._draw_preview()

    def _delete(self):
        if self.mode == "cosmetics":
            return
        if self._premium() and (self.mode == "capes" or self.sel == PREM_SKIN_ID):
            return
        if self.mode == "capes":
            c = self._find_cape(self.sel_cape)
            if not c:
                return
            try:
                cape_path(c["id"]).unlink()
            except Exception:
                pass
            self.capes = [x for x in self.capes if x["id"] != c["id"]]
            capes_save(self.capes)
            if self._active_cape() == c["id"]:
                self.app.cfg["offline_cape"] = None
                save_config(self.app.cfg)
            self.sel_cape = None
            self.app.set_status("Plašt obrisan", MUTED)
            self.refresh()
            return
        s = self._find(self.sel)
        if not s:
            return
        try:
            skin_path(s["id"]).unlink()
        except Exception:
            pass
        self.items = [x for x in self.items if x["id"] != s["id"]]
        skins_save(self.items)
        if self._active_id() == s["id"]:
            self.app.cfg["offline_skin"] = self.items[0]["id"] if self.items else None
            save_config(self.app.cfg)
            self.app.refresh_avatar()
        self.sel = None
        self.app.set_status("Skin obrisan", MUTED)
        self.refresh()


class WorldsPage(ctk.CTkFrame):
    """Svjetovi (backup jednim klikom) i galerija screenshotova, za svaki folder igre."""

    def __init__(self, master, app):
        super().__init__(master, fg_color=BG, corner_radius=0)
        self.app = app
        self._token = 0
        self._imgs = []
        self._folders = []
        self.mode = "worlds"
        self._busy = set()

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=24, pady=(24, 12))
        ctk.CTkLabel(top, text="Svjetovi", font=font(26, True), text_color=TEXT).pack(side="left")
        self.folder_btn = ghost_button(top, "📁  Folder", self._open_current, height=34, size=12)
        self.folder_btn.pack(side="right")
        self.pick = ctk.CTkOptionMenu(top, values=["Obične verzije"], command=lambda _v: self._load(),
                                      width=200, height=34, corner_radius=R, fg_color=PANEL_2,
                                      button_color=PANEL_2, button_hover_color=BORDER, text_color=TEXT,
                                      dropdown_fg_color=PANEL_2, dropdown_hover_color=BORDER,
                                      dropdown_text_color=TEXT, font=font(12), dropdown_font=font(12))
        self.pick.pack(side="right", padx=(0, 8))
        self.tabs = ctk.CTkSegmentedButton(top, values=["Svjetovi", "Screenshotovi"], command=self._tab,
                                           height=34, corner_radius=R, fg_color=PANEL_2,
                                           selected_color=ACCENT, selected_hover_color=ACCENT_HOVER,
                                           unselected_color=PANEL_2, unselected_hover_color=BORDER,
                                           text_color=TEXT, font=font(12, True))
        self.tabs.set("Svjetovi")
        self.tabs.pack(side="right", padx=(0, 8))
        try:
            self.tabs._buttons_dict["Svjetovi"].configure(text_color=ON_ACCENT)
        except Exception:
            pass

        self.info = ctk.CTkLabel(self, text="", font=font(12), text_color=MUTED, anchor="w")
        self.info.pack(fill="x", padx=26, pady=(0, 6))
        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent", corner_radius=0,
                                           scrollbar_button_color=BORDER, scrollbar_button_hover_color=ACCENT_DARK)
        self.body.pack(fill="both", expand=True, padx=(24, 12), pady=(0, 16))

    # ----- izbor foldera / taba -----
    def refresh(self):
        self._folders = game_folders(self.app.cfg)
        labels = [l for l, _ in self._folders]
        cur = self.pick.get()
        self.pick.configure(values=labels)
        if cur not in labels:
            want = None
            try:
                sel = self.app.pages["home"].selected()
                if sel:
                    sd = str(instance_dir(sel))
                    want = next((l for l, p in self._folders if str(p) == sd), None)
            except Exception:
                pass
            self.pick.set(want or labels[0])
        self._load()

    def _tab(self, v):
        self.mode = "shots" if v == "Screenshotovi" else "worlds"
        try:
            for name, b in self.tabs._buttons_dict.items():
                b.configure(text_color=ON_ACCENT if name == v else TEXT)
        except Exception:
            pass
        self._load()

    def _current(self):
        lbl = self.pick.get()
        for l, p in self._folders:
            if l == lbl:
                return l, p
        return ("Obične verzije", GAME_DIR)

    def _open_current(self):
        _l, p = self._current()
        try:
            open_folder(p / ("saves" if self.mode == "worlds" else "screenshots"))
        except Exception as e:
            self.app.set_status(f"Ne mogu otvoriti folder ({e})", RED)

    def _clear(self):
        for w in self.body.winfo_children():
            w.destroy()

    def _empty(self, title, sub):
        box = card(self.body)
        box.pack(fill="x", pady=(4, 0))
        ctk.CTkLabel(box, text=title, font=font(15, True), text_color=TEXT).pack(pady=(28, 4))
        ctk.CTkLabel(box, text=sub, font=font(12), text_color=MUTED).pack(pady=(0, 28))

    def _load(self):
        self._token += 1
        tok = self._token
        label, path = self._current()
        self._clear()
        self.info.configure(text="Učitavam…")
        mode = self.mode

        def worker():
            if mode == "worlds":
                items = []
                saves = path / "saves"
                try:
                    dirs = [d for d in saves.iterdir() if (d / "level.dat").exists()]
                except Exception:
                    dirs = []
                for d in dirs:
                    try:
                        played = (d / "level.dat").stat().st_mtime
                    except Exception:
                        played = 0
                    items.append({"dir": d, "name": world_level_name(d), "played": played,
                                  "backups": len(world_backups(label, d)), "size": None})
                items.sort(key=lambda w: -w["played"])
                self.app.ui(self._show_worlds, tok, label, items)
                for w in items:                      # veličina se računa poslije, da lista odmah stigne
                    if tok != self._token:
                        return
                    w["size"] = folder_size(w["dir"])
                    self.app.ui(self._set_size, tok, w)
            else:
                try:
                    shots = sorted((path / "screenshots").glob("*.png"), key=lambda f: -f.stat().st_mtime)
                except Exception:
                    shots = []
                self.app.ui(self._show_shots, tok, shots)
                for i, f in enumerate(shots[:60]):
                    if tok != self._token:
                        return
                    try:
                        im = Image.open(f)
                        im.draft("RGB", (480, 270))
                        im = ImageOps.fit(im.convert("RGB"), (320, 180), getattr(Image, "Resampling", Image).LANCZOS)
                    except Exception:
                        continue
                    self.app.ui(self._set_thumb, tok, i, im)

        threading.Thread(target=worker, daemon=True).start()

    # ----- svjetovi -----
    def _show_worlds(self, tok, label, items):
        if tok != self._token:
            return
        self._clear()
        self._rows = {}
        if not items:
            self.info.configure(text="")
            self._empty("Još nema svjetova", "Napravi svijet u igri i pojaviće se ovdje.")
            return
        nb = len(list((BACKUP_DIR / _safe_name(label)).glob("*.zip"))) if (BACKUP_DIR / _safe_name(label)).exists() else 0
        self.info.configure(text=f"{len(items)} svjetova · backupi idu u {BACKUP_DIR / _safe_name(label)}"
                                 + (f" ({nb})" if nb else ""))
        for w in items:
            row = card(self.body)
            row.pack(fill="x", pady=(0, 10))
            icon = None
            try:
                ip = w["dir"] / "icon.png"
                if ip.exists():
                    im = Image.open(ip).convert("RGBA").resize((56, 56), Image.NEAREST)
                    icon = ctk.CTkImage(light_image=im, dark_image=im, size=(56, 56))
                    self._imgs.append(icon)
            except Exception:
                icon = None
            if icon:
                ctk.CTkLabel(row, text="", image=icon, width=56, height=56).pack(side="left", padx=(14, 12), pady=12)
            else:
                ph = ctk.CTkFrame(row, fg_color=PANEL_2, width=56, height=56, corner_radius=10)
                ph.pack(side="left", padx=(14, 12), pady=12)
                ph.pack_propagate(False)
                ctk.CTkLabel(ph, text="🌍", font=font(22)).pack(expand=True)
            mid = ctk.CTkFrame(row, fg_color="transparent")
            mid.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(mid, text=w["name"], font=font(15, True), text_color=TEXT, anchor="w").pack(anchor="w")
            sub = ctk.CTkLabel(mid, text=self._sub(w), font=font(11), text_color=MUTED, anchor="w")
            sub.pack(anchor="w")
            btns = ctk.CTkFrame(row, fg_color="transparent")
            btns.pack(side="right", padx=14)
            bk = accent_button(btns, "Backup", lambda w_=w: self._backup(label, w_), width=96, height=34)
            bk.pack(side="left")
            ghost_button(btns, "📁", lambda d=w["dir"]: open_folder(d), width=40, height=34, size=13).pack(side="left", padx=(8, 0))
            self._rows[str(w["dir"])] = (sub, bk, w)

    def _sub(self, w):
        parts = []
        if w["played"]:
            parts.append("Zadnje igrano " + time.strftime("%d.%m.%Y. %H:%M", time.localtime(w["played"])))
        parts.append(human_size(w["size"]) if w.get("size") is not None else "…")
        if w["backups"]:
            parts.append(f"{w['backups']} backup" + ("a" if w["backups"] > 1 else ""))
        return "  ·  ".join(parts)

    def _set_size(self, tok, w):
        if tok != self._token:
            return
        r = getattr(self, "_rows", {}).get(str(w["dir"]))
        if r:
            try:
                r[0].configure(text=self._sub(w))
            except Exception:
                pass

    def _backup(self, label, w):
        key = str(w["dir"])
        if key in self._busy:
            return
        self._busy.add(key)
        r = self._rows.get(key)
        if r:
            r[1].configure(text="0%", state="disabled")
        if getattr(self.app, "in_game", False):
            self.app.set_status("Igra radi: backup ide, ali sačuvaj svijet (Esc) za najsvježiju kopiju", ACCENT_LIGHT)

        def prog(f):
            def upd():
                rr = self._rows.get(key)
                if rr:
                    try:
                        rr[1].configure(text=f"{int(f * 100)}%")
                    except Exception:
                        pass
            self.app.ui(upd)

        def worker():
            try:
                out = backup_world(label, w["dir"], prog)
                err = None
            except Exception as e:
                out, err = None, e

            def done():
                self._busy.discard(key)
                rr = self._rows.get(key)
                if err:
                    self.app.set_status(f"Backup nije uspio: {err}", RED)
                else:
                    w["backups"] += 1
                    self.app.set_status(f"Backup gotov ✓  {out.name}", ACCENT_LIGHT)
                if rr:
                    try:
                        rr[1].configure(text="Backup", state="normal")
                        rr[0].configure(text=self._sub(w))
                    except Exception:
                        pass
            self.app.ui(done)

        threading.Thread(target=worker, daemon=True).start()

    # ----- screenshotovi -----
    def _show_shots(self, tok, shots):
        if tok != self._token:
            return
        self._clear()
        self._imgs = []
        self._thumbs = []
        if not shots:
            self.info.configure(text="")
            self._empty("Još nema screenshotova", "U igri pritisni F2 i slika se pojavi ovdje.")
            return
        n = len(shots)
        self.info.configure(text=f"{n} screenshotova" + (" · prikazano zadnjih 60" if n > 60 else "") + " · klik otvara sliku")
        grid = ctk.CTkFrame(self.body, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        cols = 3
        for c in range(cols):
            grid.grid_columnconfigure(c, weight=1, uniform="shots")
        for i, f in enumerate(shots[:60]):
            cell = ctk.CTkFrame(grid, fg_color=PANEL, corner_radius=14, border_width=1, border_color=BORDER)
            cell.grid(row=i // cols, column=i % cols, sticky="nsew", padx=5, pady=5)
            img = ctk.CTkLabel(cell, text="", width=240, height=135, fg_color=PANEL_2, corner_radius=10, cursor="hand2")
            img.pack(fill="x", padx=8, pady=(8, 4))
            ctk.CTkLabel(cell, text=time.strftime("%d.%m.%Y. %H:%M", time.localtime(f.stat().st_mtime)),
                         font=font(10), text_color=MUTED).pack(anchor="w", padx=10, pady=(0, 8))
            for wdg in (img, cell):
                wdg.bind("<Button-1>", lambda e, p=f: self._open_shot(p))
            hover_glow(cell, border_color=lambda c: _mix(c, ACCENT, 0.8))
            self._thumbs.append(img)

    def _set_thumb(self, tok, i, im):
        if tok != self._token or i >= len(getattr(self, "_thumbs", [])):
            return
        try:
            ci = ctk.CTkImage(light_image=im, dark_image=im, size=(240, 135))
            self._imgs.append(ci)
            self._thumbs[i].configure(image=ci)
        except Exception:
            pass

    def _open_shot(self, p):
        try:
            open_file(p)
        except Exception as e:
            self.app.set_status(f"Ne mogu otvoriti sliku ({e})", RED)


_SETTINGS_TEX = None


def settings_backdrop(w, h):
    """FELYX tekstura (prednja strana panorame, s mačkom) razvučena na (w, h): oštra i zamućena verzija."""
    global _SETTINGS_TEX
    from PIL import ImageDraw
    if _SETTINGS_TEX is None:
        _SETTINGS_TEX = _felyx_panorama(512)[0].convert("RGB")
    tex = _SETTINGS_TEX
    sc = max(w / tex.width, h / tex.height)
    im = tex.resize((max(w, int(tex.width * sc) + 1), max(h, int(tex.height * sc) + 1)), Image.LANCZOS)
    x0, y0 = (im.width - w) // 2, max(0, int((im.height - h) * 0.35))
    im = im.crop((x0, y0, x0 + w, y0 + h))
    # blagi sjaj u boji teme (ACCENT) da pozadina ne bude ravna
    try:
        ac = tuple(int(ACCENT.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        ac = (34, 197, 94)
    glow = Image.new("RGB", (w, h), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-w // 4, int(h * 0.55), w // 2, int(h * 1.4)], fill=tuple(c // 3 for c in ac))
    gd.ellipse([int(w * 0.6), -h // 3, int(w * 1.3), int(h * 0.45)], fill=tuple(c // 5 for c in ac))
    glow = glow.filter(ImageFilter.GaussianBlur(max(w, h) // 8))
    sharp = ImageChops_add(im, glow)
    small = sharp.resize((max(1, w // 4), max(1, h // 4)), Image.BILINEAR)
    blurred = small.filter(ImageFilter.GaussianBlur(7)).resize((w, h), Image.BICUBIC)
    blurred = ImageEnhance.Brightness(blurred).enhance(0.72)
    return sharp, blurred


def ImageChops_add(a, b):
    from PIL import ImageChops
    return ImageChops.add(a, b)


class SettingsPage(ctk.CTkFrame):
    def _open_dir(self, path):
        try:
            open_folder(path)
            self.app.set_status(f"Otvoren folder: {path}", ACCENT_LIGHT)
        except Exception as e:
            self.app.set_status(f"Ne mogu otvoriti folder ({e}): {path}", "#f87171")

    def _refresh_worlds(self):
        try:
            n = len(shared_worlds())
            shots = len(list(SHOTS_DIR.glob("*.png"))) if SHOTS_DIR.exists() else 0
            self.worlds_lbl.configure(text=f"{n} svjetova · {shots} screenshotova · sve verzije dijele {WORLDS_DIR}")
        except Exception:
            pass

    def _backup_all(self):
        if getattr(self.app, "in_game", False):
            self.bk_lbl.configure(text="Zatvori igru prije backupa (svijet se mijenja dok igraš).", text_color=RED)
            return
        if not shared_worlds():
            self.bk_lbl.configure(text="Nema svjetova za backup.", text_color=MUTED)
            return
        self.bk_btn.configure(text="Pravim backup…", state="disabled")

        def prog(frac, w):
            self.app.ui(lambda: self.bk_lbl.configure(text=f"{int(frac * 100)}%  ·  {w.name}", text_color=MUTED))

        def work():
            try:
                n, d = backup_all_worlds(prog)
                msg, col = f"Backup gotov ✓  {n} svjetova u {d}", EMERALD
            except Exception as e:
                msg, col = f"Backup nije uspio ({e})", RED
            self.app.ui(lambda: (self.bk_lbl.configure(text=msg, text_color=col),
                                 self.bk_btn.configure(text="💾  Backup svih svjetova", state="normal")))
        threading.Thread(target=work, daemon=True).start()

    def _check_update(self):
        if not update_url(self.app.cfg):
            self.upd_lbl.configure(text="Link za update nije postavljen (UPDATE_URL).", text_color=MUTED)
            return
        self.upd_btn.configure(text="Provjeravam…", state="disabled")

        def res(info, err):
            self.upd_btn.configure(text="🔄  Provjeri update", state="normal")
            if err:
                self.upd_lbl.configure(text=f"Ne mogu provjeriti ({err})", text_color=RED)
            elif info:
                self.upd_lbl.configure(text=f"Nova verzija {info['version']} ✓", text_color=EMERALD)
            else:
                self.upd_lbl.configure(text="Imaš najnoviju verziju ✓", text_color=MUTED)
        self.app.cfg.pop("skip_update", None)
        self.app.check_for_update(silent=False, on_result=res)

    def _open_logs(self):
        home = getattr(self.app, "pages", {}).get("home")
        try:
            path = home.game_folder() if home else GAME_DIR
        except Exception:
            path = GAME_DIR
        self._open_dir(Path(path) / "logs")

    def _open_game_dir(self):
        home = getattr(self.app, "pages", {}).get("home")
        try:
            path = home.game_folder() if home else GAME_DIR
        except Exception:
            path = GAME_DIR
        self._open_dir(path)

    def __init__(self, master, app: Launcher):
        super().__init__(master, fg_color=BG, corner_radius=0)
        self.app = app
        # Pozadina ko na Lunaru: naša FELYX tekstura (zvijezde + mačka), zamućena iza panela s podešavanjima
        import tkinter as _tk
        self._bg = _tk.Label(self, bd=0, highlightthickness=0, bg=BG)
        self._bg.place(x=0, y=0, relwidth=1, relheight=1)
        self._bg_size = None
        self._bg_frames = None
        self._bg_job = None
        self._bg_photo = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        sheet = ctk.CTkFrame(self, fg_color=SETTINGS_SHEET, corner_radius=20, border_width=1, border_color=BORDER)
        sheet.grid(row=0, column=0, sticky="nsew", padx=34, pady=28)
        self.sheet = sheet
        self.bind("<Configure>", self._bg_resize, add="+")
        ctk.CTkLabel(sheet, text="Podešavanja", font=font(26, True), text_color=TEXT).pack(anchor="w", padx=24, pady=(22, 12))
        grid = ctk.CTkScrollableFrame(sheet, fg_color="transparent", corner_radius=0,
                                      scrollbar_button_color=BORDER, scrollbar_button_hover_color=ACCENT_DARK)
        grid.pack(fill="both", expand=True, padx=(24, 12))
        grid.grid_columnconfigure((0, 1), weight=1, uniform="s")

        # Nalog
        acc = card(grid)
        acc.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 16))
        ctk.CTkLabel(acc, text="NALOG", font=font(12, True), text_color=ACCENT).pack(anchor="w", padx=18, pady=(16, 8))
        self.acc_state = ctk.CTkLabel(acc, text="", font=font(14, True), text_color=TEXT, justify="left")
        self.acc_state.pack(anchor="w", padx=18)
        ms_row = ctk.CTkFrame(acc, fg_color="transparent")
        ms_row.pack(fill="x", padx=18, pady=(8, 10))
        self.ms_btn = accent_button(ms_row, "Prijavi se (Microsoft)", self._ms_toggle, height=34)
        self.ms_btn.pack(side="left")
        self.client_id = ctk.CTkEntry(acc, height=34, corner_radius=R, fg_color=PANEL_2, border_color=BORDER,
                                      text_color=TEXT, placeholder_text="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx")
        # polje za Azure Client ID je sakriveno: prijava radi bez njega
        ctk.CTkLabel(acc, text="Ime igrača (offline)", font=font(12), text_color=MUTED).pack(anchor="w", padx=18)
        self.username = ctk.CTkEntry(acc, height=34, corner_radius=R, fg_color=PANEL_2, border_color=BORDER, text_color=TEXT)
        self.username.pack(fill="x", padx=18, pady=(2, 12))
        ctk.CTkLabel(acc, text="SAČUVANI NALOZI", font=font(10, True), text_color=MUTED).pack(anchor="w", padx=18)
        self.acc_list = ctk.CTkFrame(acc, fg_color="transparent")
        self.acc_list.pack(fill="x", padx=18, pady=(4, 2))
        addrow = ctk.CTkFrame(acc, fg_color="transparent")
        addrow.pack(fill="x", padx=18, pady=(0, 18))
        ghost_button(addrow, "+ Microsoft nalog", self._add_ms, height=30, size=12).pack(side="left")
        ghost_button(addrow, "+ Offline nalog", self._add_offline, height=30, size=12).pack(side="left", padx=(8, 0))

        # Launcher
        lch = card(grid)
        lch.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=(0, 16))
        ctk.CTkLabel(lch, text="LAUNCHER", font=font(12, True), text_color=ACCENT).pack(anchor="w", padx=18, pady=(16, 8))
        self.close_sw = ctk.CTkSwitch(lch, text="Sakrij launcher dok igraš", progress_color=ACCENT, button_color=ON_ACCENT, button_hover_color="#2a2a2f",
                                      text_color=TEXT, font=font(13))
        self.close_sw.pack(anchor="w", padx=18, pady=6)
        self.console_sw = ctk.CTkSwitch(lch, text="Prikaži konzolu (Windows)", progress_color=ACCENT, button_color=ON_ACCENT, button_hover_color="#2a2a2f",
                                        text_color=TEXT, font=font(13))
        self.console_sw.pack(anchor="w", padx=18, pady=6)
        self.discord_sw = ctk.CTkSwitch(lch, text="Discord status (prikaži šta igraš)", progress_color=ACCENT, button_color=ON_ACCENT, button_hover_color="#2a2a2f",
                                        text_color=TEXT, font=font(13))
        self.discord_sw.pack(anchor="w", padx=18, pady=(6, 2))
        self.discord_state = ctk.CTkLabel(lch, text="", font=font(11), text_color=MUTED, anchor="w")
        self.discord_state.pack(anchor="w", padx=18, pady=(0, 10))
        frow = ctk.CTkFrame(lch, fg_color="transparent")
        frow.pack(fill="x", padx=18, pady=(0, 6))
        ghost_button(frow, "📁  Folder igre", self._open_game_dir, height=32, size=12).pack(side="left")
        ghost_button(frow, "📁  FELYX folder", lambda: self._open_dir(BASE), height=32, size=12).pack(side="left", padx=(8, 0))
        ghost_button(frow, "📄  Logovi", self._open_logs, height=32, size=12).pack(side="left", padx=(8, 0))
        self.folder_lbl = ctk.CTkLabel(lch, text=f"Sve je u: {BASE}", font=font(11), text_color=MUTED, anchor="w",
                                       wraplength=360, justify="left")
        self.folder_lbl.pack(anchor="w", padx=18, pady=(0, 8))
        urow = ctk.CTkFrame(lch, fg_color="transparent")
        urow.pack(fill="x", padx=18, pady=(0, 18))
        ctk.CTkLabel(urow, text=f"Verzija {APP_VERSION}", font=font(12, True), text_color=TEXT).pack(side="left")
        self.upd_btn = ghost_button(urow, "🔄  Provjeri update", self._check_update, height=30, size=12)
        self.upd_btn.pack(side="left", padx=(10, 0))
        self.upd_lbl = ctk.CTkLabel(urow, text="", font=font(11), text_color=MUTED)
        self.upd_lbl.pack(side="left", padx=(10, 0))

        # Java i RAM
        self.total_ram = total_ram_gb()
        self.max_ram = max_ram_gb()
        self.rec_ram = recommended_ram_gb()
        java = card(grid)
        java.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(0, 16))
        ctk.CTkLabel(java, text="RAM I JAVA", font=font(12, True), text_color=ACCENT).pack(anchor="w", padx=18, pady=(16, 8))
        top = ctk.CTkFrame(java, fg_color="transparent")
        top.pack(fill="x", padx=18)
        ctk.CTkLabel(top, text="RAM za igru", font=font(14, True), text_color=TEXT).pack(side="left")
        self.ram_label = ctk.CTkLabel(top, text="", font=font(22, True), text_color=ACCENT)
        self.ram_label.pack(side="right")
        self.ram = ctk.CTkSlider(java, from_=1, to=self.max_ram, number_of_steps=max(1, self.max_ram - 1), height=18,
                                 progress_color=ACCENT, button_color=ACCENT, button_hover_color=ACCENT_HOVER,
                                 fg_color=BORDER, command=lambda v: self._ram_changed())
        self.ram.pack(fill="x", padx=18, pady=(8, 6))
        info = ctk.CTkFrame(java, fg_color="transparent")
        info.pack(fill="x", padx=18)
        pc = f"Računar ima {self.total_ram} GB" if self.total_ram else "Ne mogu da pročitam koliko RAM-a ima računar"
        ctk.CTkLabel(info, text=f"{pc}  ·  preporučeno {self.rec_ram} GB", font=font(12),
                     text_color=MUTED).pack(side="left")
        presets = ctk.CTkFrame(info, fg_color="transparent")
        presets.pack(side="right")
        for label, val in [("Preporučeno", self.rec_ram), ("4 GB", 4), ("6 GB", 6), ("8 GB", 8)]:
            if val <= self.max_ram:
                ghost_button(presets, label, lambda v=val: self._set_ram(v), height=28, size=12,
                             width=10).pack(side="left", padx=(6, 0))
        self.ram_warn = ctk.CTkLabel(java, text="", font=font(12), text_color=MUTED, justify="left")
        self.ram_warn.pack(anchor="w", padx=18, pady=(6, 8))

        self.opt_sw = ctk.CTkSwitch(java, text="Optimizovani Java flagovi (G1GC, manje zastajkivanja)",
                                    progress_color=ACCENT, button_color=ON_ACCENT, button_hover_color="#2a2a2f", text_color=TEXT, font=font(13))
        self.opt_sw.pack(anchor="w", padx=18, pady=(4, 10))

        ctk.CTkLabel(java, text="Java putanja (prazno = automatski, launcher skida pravu Javu za svaku verziju)",
                     font=font(12), text_color=MUTED).pack(anchor="w", padx=18)
        jrow = ctk.CTkFrame(java, fg_color="transparent")
        jrow.pack(fill="x", padx=18, pady=(2, 10))
        self.java_path = ctk.CTkEntry(jrow, height=36, corner_radius=R, fg_color=PANEL_2, border_color=BORDER,
                                      text_color=TEXT, placeholder_text="Automatski")
        self.java_path.pack(side="left", fill="x", expand=True)
        ghost_button(jrow, "Izaberi…", self._pick_java, width=90, height=36).pack(side="left", padx=(8, 0))
        ghost_button(jrow, "Auto", lambda: self.java_path.delete(0, "end"), width=60, height=36).pack(side="left", padx=(6, 0))

        ctk.CTkLabel(java, text="Dodatni JVM argumenti (za napredne)", font=font(12), text_color=MUTED).pack(anchor="w", padx=18)
        self.jvm = ctk.CTkEntry(java, height=36, corner_radius=R, fg_color=PANEL_2, border_color=BORDER,
                                text_color=TEXT, placeholder_text="npr. -Dfile.encoding=UTF-8")
        self.jvm.pack(fill="x", padx=18, pady=(2, 8))
        self.cmd_preview = ctk.CTkLabel(java, text="", font=ctk.CTkFont(family="Consolas", size=11),
                                        text_color=MUTED, wraplength=820, justify="left")
        self.cmd_preview.pack(anchor="w", padx=18, pady=(0, 16))
        for w in (self.jvm,):
            w.bind("<KeyRelease>", lambda e: self._ram_changed())
        self.opt_sw.configure(command=self._ram_changed)

        # Igra
        game = card(grid)
        game.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(0, 8))
        ctk.CTkLabel(game, text="PROZOR IGRE", font=font(12, True), text_color=ACCENT).pack(anchor="w", padx=18, pady=(16, 8))
        self.fs_sw = ctk.CTkSwitch(game, text="Fullscreen", progress_color=ACCENT, button_color=ON_ACCENT, button_hover_color="#2a2a2f", text_color=TEXT, font=font(13),
                                   command=self._res_state)
        self.fs_sw.pack(anchor="w", padx=18, pady=4)
        self.smooth_sw = ctk.CTkSwitch(game, text="Smooth mod (glađa igra: sav RAM odmah, manje senki/čestica, bez FPS limita)",
                                       progress_color=ACCENT, button_color=ON_ACCENT, button_hover_color="#2a2a2f",
                                       text_color=TEXT, font=font(13), command=lambda: self._ram_changed())
        self.smooth_sw.pack(anchor="w", padx=18, pady=4)
        rrow = ctk.CTkFrame(game, fg_color="transparent")
        rrow.pack(fill="x", padx=18, pady=(4, 16))
        self.res_sw = ctk.CTkSwitch(rrow, text="Svoja veličina prozora", progress_color=ACCENT, button_color=ON_ACCENT, button_hover_color="#2a2a2f", text_color=TEXT,
                                    font=font(13), command=self._res_state)
        self.res_sw.pack(side="left")
        self.res_w = ctk.CTkEntry(rrow, width=80, height=32, corner_radius=R, fg_color=PANEL_2, border_color=BORDER,
                                  text_color=TEXT, justify="center")
        self.res_w.pack(side="left", padx=(16, 4))
        ctk.CTkLabel(rrow, text="×", font=font(14), text_color=MUTED).pack(side="left")
        self.res_h = ctk.CTkEntry(rrow, width=80, height=32, corner_radius=R, fg_color=PANEL_2, border_color=BORDER,
                                  text_color=TEXT, justify="center")
        self.res_h.pack(side="left", padx=4)
        for label, (w_, h_) in [("720p", (1280, 720)), ("1080p", (1920, 1080))]:
            ghost_button(rrow, label, lambda a=w_, b=h_: self._set_res(a, b), width=10, height=30,
                         size=12).pack(side="left", padx=(8, 0))

        # Svjetovi, backup i screenshotovi (sve je u .felyx)
        wcard = card(grid)
        wcard.grid(row=3, column=0, columnspan=2, sticky="nsew", pady=(8, 8))
        ctk.CTkLabel(wcard, text="SVJETOVI I SCREENSHOTOVI", font=font(12, True), text_color=ACCENT).pack(anchor="w", padx=18, pady=(16, 4))
        self.worlds_lbl = ctk.CTkLabel(wcard, text="", font=font(12), text_color=MUTED, anchor="w", justify="left")
        self.worlds_lbl.pack(anchor="w", padx=18, pady=(0, 8))
        wrow = ctk.CTkFrame(wcard, fg_color="transparent")
        wrow.pack(fill="x", padx=18, pady=(0, 6))
        ghost_button(wrow, "🌍  Svjetovi", lambda: self._open_dir(WORLDS_DIR), height=32, size=12).pack(side="left")
        self.bk_btn = accent_button(wrow, "💾  Backup svih svjetova", self._backup_all, height=32)
        self.bk_btn.pack(side="left", padx=(8, 0))
        ghost_button(wrow, "📦  Backupi", lambda: self._open_dir(BACKUP_DIR / "svjetovi"), height=32,
                     size=12).pack(side="left", padx=(8, 0))
        ghost_button(wrow, "🖼  Screenshotovi", lambda: self._open_dir(SHOTS_DIR), height=32,
                     size=12).pack(side="left", padx=(8, 0))
        self.bk_lbl = ctk.CTkLabel(wcard, text="", font=font(11), text_color=MUTED, anchor="w")
        self.bk_lbl.pack(anchor="w", padx=18, pady=(0, 16))

        bottom = ctk.CTkFrame(sheet, fg_color="transparent")
        bottom.pack(fill="x", padx=24, pady=16)
        self.saved = ctk.CTkLabel(bottom, text="", font=font(12), text_color=ACCENT)
        self.saved.pack(side="left")
        accent_button(bottom, "Sačuvaj", self._save, width=140, height=40).pack(side="right")

    # ----- zamućena pozadina (FELYX tekstura) -----
    def _bg_resize(self, e=None):
        try:
            if e is not None and e.widget is not self:
                return
            w, h = self.winfo_width(), self.winfo_height()
        except Exception:
            return
        if w < 50 or h < 50 or (w, h) == self._bg_size:
            return
        self._bg_size = (w, h)
        if self._bg_job:
            try:
                self.after_cancel(self._bg_job)
            except Exception:
                pass
        self._bg_job = self.after(120, self._bg_render)

    def _bg_render(self):
        self._bg_job = None
        size = self._bg_size
        if not size:
            return

        def worker():
            try:
                sharp, blurred = settings_backdrop(*size)
            except Exception:
                return
            self.app.ui(self._bg_ready, size, sharp, blurred)

        threading.Thread(target=worker, daemon=True).start()

    def _bg_ready(self, size, sharp, blurred):
        if size != self._bg_size:
            return
        self._bg_frames = (sharp, blurred)
        self._bg_show(blurred)

    def _bg_show(self, im):
        from PIL import ImageTk
        try:
            self._bg_photo = ImageTk.PhotoImage(im)
            self._bg.configure(image=self._bg_photo)
            self._bg.lower()
        except Exception:
            pass

    def _bg_blur_in(self):
        """Kad uđeš u podešavanja, pozadina se zamuti (oštro -> mutno), ko na Lunaru."""
        fr = self._bg_frames
        if not fr:
            return
        sharp, blurred = fr
        t0 = time.perf_counter()
        DUR = 0.35
        tok = object()
        self._bg_tok = tok

        def tick():
            if getattr(self, "_bg_tok", None) is not tok or self._bg_frames is not fr:
                return
            k = _ease_out(min(1.0, (time.perf_counter() - t0) / DUR))
            try:
                self._bg_show(blurred if k >= 1.0 else Image.blend(sharp, blurred, k))
            except Exception:
                return
            if k < 1.0:
                self.after(16, tick)
        tick()

    def _glow_switches(self):
        """Kad uključiš prekidač, kratko zasvetli pa se smiri u bijelu."""
        def flash(sw):
            try:
                if not sw.get():
                    return
            except Exception:
                return
            t0 = time.perf_counter()

            def tick():
                k = _ease_out(min(1.0, (time.perf_counter() - t0) / 0.45))
                try:
                    sw.configure(progress_color=_mix("#ffffff", ACCENT, k),
                                 text_color=_mix(ACCENT_LIGHT, TEXT, k))
                except Exception:
                    return
                if k < 1.0:
                    sw.after(16, tick)
            tick()
        for name, w in list(vars(self).items()):
            if name.endswith("_sw") and isinstance(w, ctk.CTkSwitch):
                try:
                    w.bind("<Button-1>", lambda e, sw=w: sw.after(20, lambda: flash(sw)), add="+")
                except Exception:
                    pass

    def refresh(self):
        if not getattr(self, "_glow_ready", False):
            self._glow_ready = True
            self._glow_switches()
        self._bg_blur_in()
        self._refresh_worlds()
        c = self.app.cfg
        self.username.delete(0, "end")
        self.username.insert(0, c["username"])
        self.jvm.delete(0, "end")
        if c.get("jvm_args"):
            self.jvm.insert(0, c["jvm_args"])
        (self.opt_sw.select if c.get("java_opt", True) else self.opt_sw.deselect)()
        self.java_path.delete(0, "end")
        if c.get("java_path"):
            self.java_path.insert(0, c["java_path"])
        (self.fs_sw.select if c.get("fullscreen") else self.fs_sw.deselect)()
        (self.smooth_sw.select if c.get("smooth_mode") else self.smooth_sw.deselect)()
        (self.res_sw.select if c.get("res_custom") else self.res_sw.deselect)()
        self._set_res(c.get("res_w", 1280), c.get("res_h", 720))
        self._set_ram(min(int(c["ram_gb"]), self.max_ram))
        (self.close_sw.select if c.get("close_on_launch") else self.close_sw.deselect)()
        (self.console_sw.select if c.get("show_console") else self.console_sw.deselect)()
        (self.discord_sw.select if c.get("discord_rpc", True) else self.discord_sw.deselect)()
        self._discord_status()
        self.client_id.delete(0, "end")
        if c.get("ms_client_id"):
            self.client_id.insert(0, c["ms_client_id"])
        self._update_account()
        self.saved.configure(text="")

    # ----- RAM / Java / prozor -----
    def _set_ram(self, gb):
        self.ram.set(gb)
        self._ram_changed()

    def _ram_changed(self, *_):
        gb = int(round(self.ram.get()))
        self.ram_label.configure(text=f"{gb} GB")
        if gb < 2:
            msg, col = "Malo za novije verzije, igra može da se sruši. Za 1.17+ stavi bar 2–4 GB.", RED
        elif self.total_ram and gb > self.total_ram * 0.75:
            msg, col = "Previše: Windowsu ostaje premalo, igra će više seckati nego sa manje RAM-a.", RED
        elif gb > 10:
            msg, col = "Više od 8–10 GB treba samo za teške modpackove; za vanilla ne pomaže.", MUTED
        else:
            msg, col = "Ovo je dobro ✓  Igra dobija tačno ovoliko memorije (-Xmx).", ACCENT
        self.ram_warn.configure(text=msg, text_color=col)
        tmp = dict(self.app.cfg, ram_gb=gb, java_opt=bool(self.opt_sw.get()), jvm_args=self.jvm.get(),
                   smooth_mode=bool(getattr(self, "smooth_sw", None) and self.smooth_sw.get()))
        args, _ = build_jvm_args(tmp)
        self.cmd_preview.configure(text="Ide u igru:  " + " ".join(args))

    def _pick_java(self):
        from tkinter import filedialog
        ft = [("Java", "java.exe javaw.exe"), ("Svi fajlovi", "*.*")] if os.name == "nt" else [("Svi fajlovi", "*")]
        path = filedialog.askopenfilename(title="Izaberi java.exe", filetypes=ft)
        if path:
            self.java_path.delete(0, "end")
            self.java_path.insert(0, path)

    def _set_res(self, w, h):
        for e, v in ((self.res_w, w), (self.res_h, h)):
            e.configure(state="normal")
            e.delete(0, "end")
            e.insert(0, str(v))
        self._res_state()

    def _res_state(self):
        fs = bool(self.fs_sw.get())
        if fs:
            self.res_sw.configure(state="disabled")
        else:
            self.res_sw.configure(state="normal")
        on = bool(self.res_sw.get()) and not fs
        for e in (self.res_w, self.res_h):
            e.configure(state="normal" if on else "disabled", text_color=TEXT if on else MUTED)

    def _update_account(self):
        acc = self.app.cfg.get("account")
        if acc:
            self.acc_state.configure(text=f"Microsoft: {acc['name']}")
            self.ms_btn.configure(text="Odjavi se", fg_color=PANEL_2, hover_color=BORDER, text_color=TEXT, state="normal")
        else:
            self.acc_state.configure(text=f"Offline: {self.app.cfg['username']}")
            self.ms_btn.configure(text="Prijavi se (Microsoft)", fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                  text_color=ON_ACCENT, state="normal")
        self._render_accounts()

    def _render_accounts(self):
        box = getattr(self, "acc_list", None)
        if box is None:
            return
        for w in box.winfo_children():
            w.destroy()
        for e in self.app.accounts_sync():
            active = self.app.is_active_account(e)
            row = ctk.CTkFrame(box, fg_color=PANEL_2, corner_radius=10, border_width=1,
                               border_color=ACCENT_DARK if active else BORDER)
            row.pack(fill="x", pady=(0, 6))
            ctk.CTkLabel(row, text="●", font=font(11), width=14,
                         text_color="#4ade80" if e.get("type") == "ms" else MUTED).pack(side="left", padx=(10, 4))
            ctk.CTkLabel(row, text=e.get("name") or "?", font=font(13, True), text_color=TEXT).pack(side="left")
            ctk.CTkLabel(row, text="Microsoft" if e.get("type") == "ms" else "Offline", font=font(10),
                         text_color=MUTED).pack(side="left", padx=8)
            ctk.CTkButton(row, text="✕", width=28, height=26, corner_radius=8, fg_color="transparent",
                          hover_color=BORDER, text_color=MUTED, font=font(12),
                          command=lambda x=e: self.app.remove_account(x)).pack(side="right", padx=(0, 6), pady=5)
            if active:
                ctk.CTkLabel(row, text="AKTIVAN", font=font(9, True), text_color=ACCENT).pack(side="right", padx=6)
            else:
                ctk.CTkButton(row, text="Koristi", width=64, height=26, corner_radius=8, fg_color=ACCENT,
                              hover_color=ACCENT_HOVER, text_color=ON_ACCENT, font=font(11, True),
                              command=lambda x=e: self._use_account(x)).pack(side="right", padx=4, pady=5)

    def _use_account(self, e):
        self.app.switch_account(e)
        self.refresh()

    def _add_ms(self):
        self.saved.configure(text="")

        def done(ok, info):
            self._update_account()
            self.saved.configure(text=f"Dodan nalog {info} ✓" if ok else f"Greška: {info}",
                                 text_color=ACCENT if ok else RED)
        self.app.add_ms_account(done)

    def _add_offline(self):
        self.app.add_offline_account()
        self.refresh()

    def _ms_toggle(self):
        if self.app.cfg.get("account"):
            self.app.ms_logout()
            self._update_account()
            return
        self.ms_btn.configure(text="Prijava u toku…", state="disabled")
        self.saved.configure(text="")

        def done(ok, info):
            self._update_account()
            self.app.refresh_avatar()
            self.app.refresh_statusbar()
            self.saved.configure(text=f"Prijavljen kao {info} ✓" if ok else f"Greška: {info}",
                                 text_color=ACCENT if ok else RED)

        self.app.ms_login(done)

    def _save(self):
        name = self.username.get().strip()
        if not (3 <= len(name) <= 16) or not all(ch.isalnum() or ch == "_" for ch in name):
            self.saved.configure(text="Ime: 3–16 karaktera, slova, brojevi i _", text_color=RED)
            return
        c = self.app.cfg
        if not c.get("account") and (c.get("username") or "").lower() != name.lower():
            # promjena imena offline naloga = preimenovanje, ne novi nalog
            old = (c.get("username") or "").lower()
            c["accounts"] = [x for x in c.get("accounts", [])
                             if not (x.get("type") != "ms" and (x.get("name") or "").lower() == old)]
        c["username"] = name
        try:
            rw, rh = int(self.res_w.get()), int(self.res_h.get())
            if not (320 <= rw <= 7680 and 240 <= rh <= 4320):
                raise ValueError
        except ValueError:
            self.saved.configure(text="Veličina prozora: unesi brojeve, npr. 1280 × 720", text_color=RED)
            return
        jp = self.java_path.get().strip().strip('"')
        if jp and not Path(jp).is_file():
            self.saved.configure(text="Java putanja ne postoji, izaberi java.exe ili klikni Auto", text_color=RED)
            return
        c["ram_gb"] = int(round(self.ram.get()))
        c["jvm_args"] = self.jvm.get().strip()
        c["java_opt"] = bool(self.opt_sw.get())
        c["java_path"] = jp
        c["fullscreen"] = bool(self.fs_sw.get())
        c["smooth_mode"] = bool(self.smooth_sw.get())
        c["res_custom"] = bool(self.res_sw.get())
        c["res_w"], c["res_h"] = rw, rh
        c["close_on_launch"] = bool(self.close_sw.get())
        c["show_console"] = bool(self.console_sw.get())
        c["discord_rpc"] = bool(self.discord_sw.get())
        self.app.save()
        self.app.refresh_avatar()
        self.app.refresh_statusbar()
        self.saved.configure(text="Sačuvano ✓", text_color=ACCENT)
        self.app.apply_discord()
        self.after(1500, self._discord_status)

    def _discord_status(self):
        rpc = getattr(self.app, "rpc", None)
        if rpc is None:
            txt, col = "Discord: pokreće se…", MUTED
        else:
            txt = f"Discord: {rpc.status}"
            col = ACCENT_LIGHT if "✓" in rpc.status else MUTED
        self.discord_state.configure(text=txt, text_color=col)


FELYX_LOGO_B64 = (
    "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"
)


if __name__ == "__main__":
    try:
        set_app_id()
        hide_console()
        Launcher().mainloop()
    except Exception:
        _fatal("Launcher je pukao:\n\n" + traceback.format_exc())
