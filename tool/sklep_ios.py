"""Robi zrzuty ekranu ORIGAMI na iPhone'a (PL i EN) i wgrywa je razem z opisami
do App Store Connect przez API (klucz ASC z sekretów GitHuba).
Uruchamiane przez .github/workflows/sklep-ios.yml."""
import asyncio, base64, hashlib, json, os, re, sys, time
import jwt, requests
from PIL import Image
from playwright.async_api import async_playwright

APP_ID = "6840319520"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GAME = os.path.join(ROOT, "assets", "web", "index.html")
OUT = os.path.join(ROOT, "sklep_out")
os.makedirs(OUT + "/raw", exist_ok=True)

TUT = {k: 1 for k in "tut_fold tut_target tut_puzzle tut_master tut_color tut_decoy tut_stars tut_flip tut_layer tut_memory tut_exact tut_boss tut_turn".split()}
SOLVE = """n=>{for(let k=0;k<n&&!G.won;k++){const ns=nextStep();if(!ns)break;if(ns.flip){commitFlip();continue;}const z=ns.s.top?topZAt(G.st,ns.s.g):0;commitFold(ns.k,ns.s.L,ns.s.s,z);}}"""

CAP = {
 "pl": [("1_fold", "Składaj prawdziwe<br>origami", "Po prostu przeciągnij papier palcem"),
        ("2_wake", "Obudź papierowe<br>duszki", "Każdy złożony model ożywa"),
        ("4_level", "144 modele,<br>coraz trudniej", "Odwracanie, warstwy i składanie z pamięci"),
        ("6_chapters", "12 magicznych<br>krain", "Od kwitnącej wiśni po gwiezdną noc"),
        ("7_album", "Zbierz całą<br>kolekcję", "Każdy duszek trafia do Twojego albumu"),
        ("5_home", "Chwila spokoju<br>z papierem", "Relaksująca muzyka i klimat")],
 "en": [("1_fold", "Fold real<br>origami", "Simply drag the paper with your finger"),
        ("2_wake", "Awaken<br>paper spirits", "Every finished model comes alive"),
        ("4_level", "144 models,<br>rising challenge", "Flips, layers and folding from memory"),
        ("6_chapters", "12 magical<br>worlds", "From cherry blossoms to starry nights"),
        ("7_album", "Collect<br>them all", "Every spirit joins your album"),
        ("5_home", "A calm moment<br>with paper", "Relaxing music and atmosphere")]}

TEXT = {
 "pl": dict(
  subtitle="Składaj papierowe duszki",
  promotionalText="Składaj prawdziwe origami palcem i budź papierowe duszki. 144 unikalne modele w 12 magicznych krainach!",
  keywords="origami,papier,składanie,puzzle,łamigłówka,relaks,logiczna,zwierzęta,kolekcja,spokojna,zen,duszki",
  description="""Odkryj spokojną magię origami! Składaj papier palcem jak prawdziwy arkusz i patrz, jak każdy model budzi się do życia jako papierowy duszek.

JAK TO DZIAŁA
• Przeciągnij papier w stronę linii zgięcia – kartka złoży się dokładnie jak w prawdziwym origami.
• Mały podgląd celu w rogu pokazuje, co składasz.
• Ukończony model ożywa i trafia do Twojego albumu.

144 UNIKALNE MODELE
Lis, mysz, beagle, łódka, rakieta, serduszko, autko i wiele więcej – żaden model się nie powtarza. Każda kolejna kraina przynosi nowe wyzwania:
• odwracanie kartki na drugą stronę,
• zaginanie tylko górnej warstwy,
• składanie z pamięci,
• poziomy mistrzowskie i finały rozdziałów.

12 MAGICZNYCH KRAIN
Od kwitnącej wiśni, przez bambusowy las i śnieżną świątynię, po gwiezdną noc. Każda kraina ma własny klimat, kolory i muzykę.

ZBIERAJ I ODBLOKOWUJ
• Zdobywaj gwiazdki i płatki za precyzyjne składanie.
• Odblokowuj nowe wzory papieru.
• Zbierz wszystkie 144 papierowe duszki.

Idealna gra na chwilę relaksu w ciągu dnia. Zagraj w ORIGAMI i odkryj, ile radości daje kawałek papieru!"""),
 "en-US": dict(
  subtitle="Fold & awaken paper spirits",
  promotionalText="Fold real origami with your finger and awaken paper spirits. 144 unique models across 12 magical worlds!",
  keywords="origami,paper,folding,puzzle,relaxing,brain,logic,calm,zen,animals,collect,spirits,craft,casual",
  description="""Discover the calm magic of origami! Fold the paper with your finger just like a real sheet and watch every model come alive as a paper spirit.

HOW IT WORKS
• Drag the paper towards a crease line – it folds exactly like real origami.
• A small goal preview in the corner shows what you are folding.
• Every finished model comes alive and joins your album.

144 UNIQUE MODELS
Fox, mouse, beagle, boat, rocket, heart, car and many more – no model ever repeats. Every new world brings fresh challenges:
• flipping the paper over,
• folding only the top layer,
• folding from memory,
• master levels and chapter finales.

12 MAGICAL WORLDS
From cherry blossoms, through a bamboo forest and a snowy temple, to a starry night. Each world has its own mood, colours and music.

COLLECT AND UNLOCK
• Earn stars and petals for precise folding.
• Unlock new paper patterns.
• Collect all 144 paper spirits.

The perfect game for a relaxing moment in your day. Play ORIGAMI and discover how much joy a piece of paper can bring!"""),
}
SITE = "https://cube-mobile-games.web.app"
NAME_EN = "ORIGAMI: Paper Spirits"


# ---------------------------------------------------------------- zrzuty
async def capture():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for lang in ("pl", "en"):
            ctx = await b.new_context(viewport={"width": 393, "height": 852}, device_scale_factor=3,
                                      locale="pl-PL" if lang == "pl" else "en-US", is_mobile=True, has_touch=True,
                                      user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148")
            p = await ctx.new_page()
            await p.goto("file://" + GAME)
            await p.add_style_tag(content="#banner{display:none!important}")
            await p.wait_for_function("typeof mode!=='undefined'&&typeof save!=='undefined'&&save", timeout=30000)
            await p.wait_for_timeout(6000)
            try:
                await p.wait_for_function("mode==='home'", timeout=30000)
            except Exception:
                pass

            async def shot(name):
                await p.screenshot(path=f"{OUT}/raw/{lang}_{name}.png")
                print(lang, name, await p.evaluate("mode"))

            await p.evaluate("T=>{save.tut=T;Snd.sfx=()=>{};startLevel(6);hideTut();}", TUT)
            await p.wait_for_timeout(1500)
            await p.evaluate("()=>{const ns=nextStep();if(ns&&!ns.flip){commitFold(ns.k,ns.s.L,ns.s.s,0);}}")
            await p.wait_for_timeout(1200)
            sw = await p.evaluate("()=>{const ns=nextStep();if(!ns||ns.flip)return null;const s=ns.s;const g=grabOf(s.L,s.s,G.st);return [PX(g.gp),PX(g.tp)];}")
            if sw:
                await p.mouse.move(sw[0][0], sw[0][1]); await p.mouse.down()
                await p.mouse.move(sw[0][0] + (sw[1][0] - sw[0][0]) * .55, sw[0][1] + (sw[1][1] - sw[0][1]) * .55, steps=8)
                await p.wait_for_timeout(400)
            await shot("1_fold")
            if sw:
                await p.mouse.up()
            for n, tag in ((9, "2_wake"), (85, "4_level")):
                await p.evaluate("([n,T])=>{save.tut=T;closeSheet&&closeSheet('win');startLevel(n);hideTut();}", [n, TUT])
                await p.wait_for_timeout(900)
                if tag == "4_level":
                    await p.evaluate(SOLVE, 2); await p.wait_for_timeout(3500)
                else:
                    await p.evaluate(SOLVE, 16); await p.wait_for_timeout(1900)
                await shot(tag)
            await p.evaluate("()=>{closeSheet&&closeSheet('win');save.unlocked=100;save.petals=486;save.spirits=[];for(let i=0;i<96;i++)save.spirits.push({n:i,p:save.paper});for(let i=0;i<96;i++){save.best[i]=(i%7===3)?2:3};persist();goHome();}")
            await p.wait_for_timeout(1500); await shot("5_home")
            await p.evaluate("()=>openChapters(7)"); await p.wait_for_timeout(2500); await shot("6_chapters")
            await p.evaluate("()=>openAlbum()"); await p.wait_for_timeout(2500); await shot("7_album")
            await ctx.close()
        await b.close()


def tone(img):
    im = Image.open(img).convert("RGB"); w, h = im.size
    top = im.resize((1, 1), box=(0, int(h * .08), w, int(h * .25))).getpixel((0, 0))
    bot = im.resize((1, 1), box=(0, int(h * .75), w, h)).getpixel((0, 0))
    return top, bot, (.2126 * top[0] + .7152 * top[1] + .0722 * top[2]) < 120


def page(fonts, lang, key, t1, t2):
    src = f"{OUT}/raw/{lang}_{key}.png"; top, bot, dark = tone(src)
    b64 = base64.b64encode(open(src, "rb").read()).decode()
    fg = "#fff" if dark else "#2b1d24"; sub = "rgba(255,255,255,.72)" if dark else "rgba(43,29,36,.62)"
    rgb = lambda c: f"rgb({c[0]},{c[1]},{c[2]})"
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{fonts}
html,body{{margin:0;width:100vw;height:100vh;overflow:hidden}}
body{{background:linear-gradient(180deg,{rgb(top)} 0%,{rgb(bot)} 100%);position:relative;font-family:Inter}}
body:before{{content:"";position:absolute;inset:0;background:radial-gradient(120vw 60vw at 50% 8%,rgba(255,255,255,{'.10' if dark else '.45'}),transparent 70%)}}
.cap{{position:absolute;left:7vw;right:7vw;top:10.2vw;text-align:center;z-index:2}}
h1{{font-family:Lora;font-style:italic;font-weight:600;color:{fg};font-size:9.4vw;line-height:1.08;margin:0;letter-spacing:-.01em}}
p{{color:{sub};font-size:4.0vw;font-weight:500;margin:2.6vw 0 0;letter-spacing:.005em}}
.ph{{position:absolute;left:50%;transform:translateX(-50%);top:46vw;width:76vw;aspect-ratio:1179/2556;border-radius:9vw;overflow:hidden;
 box-shadow:0 0 0 1.1vw rgba(255,255,255,{'.10' if dark else '.85'}),0 5vw 12vw rgba(0,0,0,{'.45' if dark else '.18'})}}
.ph img{{width:100%;height:100%;display:block}}
</style></head><body><div class="cap"><h1>{t1}</h1><p>{t2}</p></div><div class="ph"><img src="data:image/png;base64,{b64}"></div></body></html>"""


async def compose():
    html = open(GAME, encoding="utf-8").read()
    fonts = "\n".join(re.findall(r"@font-face\{font-family:'(?:Lora|Inter)'[^}]*\}", html))
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for size, (W, H) in {"61": (1179, 2556), "67": (1320, 2868)}.items():
            p = await b.new_page(viewport={"width": W, "height": H})
            for lang in CAP:
                for i, (key, t1, t2) in enumerate(CAP[lang], 1):
                    await p.set_content(page(fonts, lang, key, t1, t2))
                    await p.evaluate("document.fonts.ready"); await p.wait_for_timeout(300)
                    await p.screenshot(path=f"{OUT}/{size}_{lang}_{i}.png")
        await b.close()


# ---------------------------------------------------------------- App Store Connect
B = "https://api.appstoreconnect.apple.com"
def H():
    now = int(time.time())
    tok = jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 1100, "aud": "appstoreconnect-v1"},
                     os.environ["ASC_PRIVATE_KEY"].replace("\r", ""), algorithm="ES256",
                     headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})
    return {"Authorization": "Bearer " + tok, "Content-Type": "application/json"}

def api(method, path, body=None, ok=(200, 201, 204)):
    r = requests.request(method, path if path.startswith("http") else B + path, headers=H(),
                         data=json.dumps(body) if body is not None else None)
    if r.status_code not in ok:
        print("API", method, path, r.status_code, r.text[:1500]); r.raise_for_status()
    return r.json() if r.text else {}


def upload_shot(set_id, path):
    data = open(path, "rb").read()
    res = api("POST", "/v1/appScreenshots", {"data": {"type": "appScreenshots",
          "attributes": {"fileName": os.path.basename(path), "fileSize": len(data)},
          "relationships": {"appScreenshotSet": {"data": {"type": "appScreenshotSets", "id": set_id}}}}})
    sid = res["data"]["id"]
    for op in res["data"]["attributes"]["uploadOperations"]:
        hdr = {h["name"]: h["value"] for h in op.get("requestHeaders", [])}
        part = data[op["offset"]: op["offset"] + op["length"]]
        r = requests.request(op["method"], op["url"], headers=hdr, data=part)
        r.raise_for_status()
    api("PATCH", f"/v1/appScreenshots/{sid}", {"data": {"type": "appScreenshots", "id": sid,
        "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(data).hexdigest()}}})


def store():
    vers = api("GET", f"/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&limit=10")["data"]
    editable = [v for v in vers if v["attributes"]["appStoreState"] in
                ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED", "INVALID_BINARY")]
    if not editable:
        print("Brak wersji do edycji:", [(v["attributes"]["versionString"], v["attributes"]["appStoreState"]) for v in vers]); sys.exit(1)
    ver = editable[0]; vid = ver["id"]
    print("Wersja:", ver["attributes"]["versionString"], ver["attributes"]["appStoreState"])
    if ver["attributes"]["versionString"] != "1.1.0":
        api("PATCH", f"/v1/appStoreVersions/{vid}", {"data": {"type": "appStoreVersions", "id": vid,
            "attributes": {"versionString": "1.1.0"}}})
        print("Numer wersji ustawiony na 1.1.0 (taki jak w buildzie)")

    # teksty strony produktu
    locs = {l["attributes"]["locale"]: l for l in api("GET", f"/v1/appStoreVersions/{vid}/appStoreVersionLocalizations")["data"]}
    print("Języki w wersji:", list(locs))
    for loc, t in TEXT.items():
        attrs = {"description": t["description"], "keywords": t["keywords"], "promotionalText": t["promotionalText"],
                 "supportUrl": SITE, "marketingUrl": SITE}
        if loc in locs:
            api("PATCH", f"/v1/appStoreVersionLocalizations/{locs[loc]['id']}",
                {"data": {"type": "appStoreVersionLocalizations", "id": locs[loc]["id"], "attributes": attrs}})
        else:
            attrs["locale"] = loc
            locs[loc] = api("POST", "/v1/appStoreVersionLocalizations", {"data": {"type": "appStoreVersionLocalizations",
                "attributes": attrs, "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": vid}}}}})["data"]
        print("Teksty wgrane:", loc)

    # podtytuł i polityka prywatności (informacje o aplikacji)
    infos = api("GET", f"/v1/apps/{APP_ID}/appInfos")["data"]
    info = next((i for i in infos if i["attributes"].get("appStoreState") in ("PREPARE_FOR_SUBMISSION", None)
                 or i["attributes"].get("state") in ("PREPARE_FOR_SUBMISSION",)), infos[0])
    ilocs = {l["attributes"]["locale"]: l for l in api("GET", f"/v1/appInfos/{info['id']}/appInfoLocalizations")["data"]}
    for loc, t in TEXT.items():
        attrs = {"subtitle": t["subtitle"], "privacyPolicyUrl": SITE}
        if loc in ilocs:
            api("PATCH", f"/v1/appInfoLocalizations/{ilocs[loc]['id']}",
                {"data": {"type": "appInfoLocalizations", "id": ilocs[loc]["id"], "attributes": attrs}})
        else:
            attrs.update({"locale": loc, "name": NAME_EN})
            api("POST", "/v1/appInfoLocalizations", {"data": {"type": "appInfoLocalizations", "attributes": attrs,
                "relationships": {"appInfo": {"data": {"type": "appInfos", "id": info["id"]}}}}})
        print("Podtytuł i prywatność:", loc)

    # zrzuty ekranu
    for loc in TEXT:
        lang = "pl" if loc == "pl" else "en"
        lid = locs[loc]["id"]
        sets = {s["attributes"]["screenshotDisplayType"]: s for s in
                api("GET", f"/v1/appStoreVersionLocalizations/{lid}/appScreenshotSets")["data"]}
        for size, dtype in (("67", "APP_IPHONE_67"), ("61", "APP_IPHONE_61")):
            if dtype in sets:
                sid = sets[dtype]["id"]
                for old in api("GET", f"/v1/appScreenshotSets/{sid}/appScreenshots")["data"]:
                    api("DELETE", f"/v1/appScreenshots/{old['id']}")
            else:
                sid = api("POST", "/v1/appScreenshotSets", {"data": {"type": "appScreenshotSets",
                      "attributes": {"screenshotDisplayType": dtype},
                      "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": lid}}}}})["data"]["id"]
            for i in range(1, 7):
                upload_shot(sid, f"{OUT}/{size}_{lang}_{i}.png")
            print("Zrzuty wgrane:", loc, dtype)


def extras():
    """Kategoria, prawa autorskie, ocena wieku – każdy krok osobno, błąd nie przerywa reszty."""
    def safe(name, fn):
        try:
            fn(); print("OK:", name)
        except Exception as e:
            print("POMINIĘTO:", name, "-", str(e)[:300])
    vers = api("GET", f"/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&limit=10")["data"]
    ver = next(v for v in vers if v["attributes"]["appStoreState"] in
               ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED", "INVALID_BINARY"))
    vid = ver["id"]
    safe("prawa autorskie", lambda: api("PATCH", f"/v1/appStoreVersions/{vid}", {"data": {"type": "appStoreVersions",
         "id": vid, "attributes": {"copyright": "2026 Cube Mobile Games"}}}))
    infos = api("GET", f"/v1/apps/{APP_ID}/appInfos")["data"]
    info = infos[0]
    safe("kategoria Gry > Łamigłówki / Swobodne", lambda: api("PATCH", f"/v1/appInfos/{info['id']}", {"data": {
         "type": "appInfos", "id": info["id"], "relationships": {
         "primaryCategory": {"data": {"type": "appCategories", "id": "GAMES"}},
         "primarySubcategoryOne": {"data": {"type": "appCategories", "id": "GAMES_PUZZLE"}},
         "primarySubcategoryTwo": {"data": {"type": "appCategories", "id": "GAMES_CASUAL"}}}}}))
    def age():
        decl = api("GET", f"/v1/appInfos/{info['id']}/ageRatingDeclaration")["data"]
        a = {k: ("NONE" if isinstance(v, str) or v is None else False) for k, v in (decl.get("attributes") or {}).items()
             if k not in ("kidsAgeBand", "ageRatingOverride", "ageRatingOverrideV2", "koreaAgeRatingOverride",
                          "developerAgeRatingInfoUrl")}
        for k in list(a):
            if k in ("advertising",):
                a[k] = True
        api("PATCH", f"/v1/ageRatingDeclarations/{decl['id']}", {"data": {"type": "ageRatingDeclarations",
            "id": decl["id"], "attributes": a}})
    safe("ocena wieku (brak treści dla dorosłych, są reklamy)", age)


if __name__ == "__main__":
    asyncio.run(capture())
    asyncio.run(compose())
    store()
    extras()
    print("GOTOWE")
