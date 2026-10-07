"""Prepara e pubblica un nuovo menu cucina partendo da un file bozza JSON.

  python menu_drafts/apply_menu.py               controllo: mostra cosa cambierebbe (non salva nulla)
  python menu_drafts/apply_menu.py --preview     crea l'anteprima locale (menu_drafts/anteprima_<bozza>.html)
  python menu_drafts/apply_menu.py --go          pubblica: sostituisce antipasti, primi, secondi, contorni, dolci
  python menu_drafts/apply_menu.py --rollback F  ripristina il menu da un backup creato da --go

Opzione: --draft FILE (predefinito: menu_drafts/autunno_inverno_2026.json)
Tocca solo le categorie cucina della modalità indicata nella bozza ("default" = Borgo).
Bar, cocktail, distillati, menu hotel, speciali e coperto restano invariati.
"""
import datetime, io, json, pathlib, sys, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
URL = "https://rzmscyptpkfhbatiouqk.supabase.co"
KEY = "sb_publishable__xWtEGf1yvEjt8gy_RGV_g_-OkLGkcX"
PIN_HASH = "8beedb9068239aa2e47b1d31c551e5cd5ce5fb1daad51479a136a2af677e06ed"
KITCHEN = ["appetizers", "primi", "secondi", "contorni", "dessert"]
LABELS = {"appetizers": "Antipasti", "primi": "Primi", "secondi": "Secondi", "contorni": "Contorni", "dessert": "Dolci"}
# Reg. UE 1169/2011, allegato II -> chiavi allergeni usate dal sito
EU = {1: "gluten", 2: "crustaceans", 3: "eggs", 4: "fish", 5: "peanuts", 6: "soy", 7: "dairy",
      8: "nuts", 9: "celery", 10: "mustard", 11: "sesame", 12: "sulfites", 13: "lupin", 14: "molluscs"}


def arg(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def load_draft():
    path = pathlib.Path(arg("--draft") or HERE / "autunno_inverno_2026.json")
    return path, json.load(io.open(path, encoding="utf-8"))


def build_items(draft):
    out = {}
    for cat in KITCHEN:
        items = []
        for d in draft["categories"].get(cat, []):
            allergens = [EU[n] for n in d.get("eu", [])] + list(d.get("extra", []))
            item = {"id": d["id"], "name": d["name"], "price": d["price"], "allergens": allergens, "image": ""}
            if d.get("description"):
                item["description"] = d["description"]
            items.append(item)
        out[cat] = items
    return out


def get_row():
    req = urllib.request.Request(URL + "/rest/v1/menu_data?id=eq.main&select=*",
                                 headers={"apikey": KEY, "Authorization": "Bearer " + KEY})
    return json.load(urllib.request.urlopen(req, timeout=20))[0]


def save(menu, specials):
    body = json.dumps({"menu": menu, "specials": specials or {}, "pinHash": PIN_HASH}).encode("utf-8")
    req = urllib.request.Request(URL + "/functions/v1/save-menu", data=body, method="POST",
                                 headers={"Content-Type": "application/json", "apikey": KEY, "Authorization": "Bearer " + KEY})
    res = json.load(urllib.request.urlopen(req, timeout=30))
    if not res.get("success"):
        raise SystemExit(f"Salvataggio fallito: {res}")


def check_ids(new, menu, mode):
    """New ids must be unique and must not collide with items outside the replaced categories."""
    ids = [i["id"] for items in new.values() for i in items]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise SystemExit(f"Id duplicati nella bozza: {sorted(dupes)}")
    taken = set()
    for m in ("default", "sunday"):
        for cat, items in menu.get(m, {}).items():
            if isinstance(items, list) and not (m == mode and cat in KITCHEN):
                taken |= {i.get("id") for i in items}
    clash = sorted(set(ids) & taken)
    if clash:
        raise SystemExit(f"Id già usati altrove nel menu: {clash}. Cambiali nella bozza.")


def show(new, live, mode):
    for cat in KITCHEN:
        old = [i["name"]["it"] for i in live["menu"][mode].get(cat, []) if i.get("type") != "subcategory"]
        print(f"\n== {LABELS[cat]}: {len(old)} piatti ora -> {len(new[cat])} nella bozza")
        for i in new[cat]:
            al = ", ".join(i["allergens"]) or "-"
            print(f"   + €{i['price']:<3} {i['name']['it']}   [{al}]")
        for n in old:
            print(f"   - {n}")


def preview(new, draft_path, mode):
    src = io.open(ROOT / "menuborgo_qr.html", encoding="utf-8").read()
    payload = json.dumps(new, ensure_ascii=False).replace("</", "<\\/")
    shim = f"""<script>
// ANTEPRIMA: sostituisce le categorie cucina con la bozza, senza toccare il menu online
(function(){{
  const DRAFT = {payload};
  const MODE = {json.dumps(mode)};
  const orig = window.fetch;
  window.fetch = async function(url, opts){{
    const res = await orig.apply(this, arguments);
    if (String(url).includes('menu_data')) {{
      const body = await res.clone().json();
      if (Array.isArray(body) && body[0] && body[0].menu && body[0].menu[MODE]) {{
        Object.assign(body[0].menu[MODE], DRAFT);
        body[0].menu_override = MODE;
      }}
      return new Response(JSON.stringify(body), {{ status: 200, headers: {{ 'Content-Type': 'application/json' }} }});
    }}
    return res;
  }};
  addEventListener('DOMContentLoaded', () => {{
    const b = document.createElement('div');
    b.textContent = 'ANTEPRIMA · {draft_path.stem.replace("_", " ")} · non ancora pubblicato';
    b.style.cssText = 'position:fixed;left:12px;bottom:74px;z-index:9999;background:#1f2937;color:#fff;font:600 12px system-ui,sans-serif;padding:7px 11px;border-radius:8px;opacity:.92;pointer-events:none';
    document.body.appendChild(b);
  }});
}})();
</script>
"""
    anchor = "  <script>\nconst fetchWithTimeout"
    if anchor not in src:
        raise SystemExit("menuborgo_qr.html è cambiato: punto di aggancio per l'anteprima non trovato")
    html = src.replace(anchor, shim + anchor, 1).replace("<head>", '<head>\n  <base href="../">', 1)
    out = HERE / f"anteprima_{draft_path.stem}.html"
    io.open(out, "w", encoding="utf-8").write(html)
    print("Anteprima:", out)


def main():
    if "--rollback" in sys.argv:
        backup = json.load(io.open(arg("--rollback"), encoding="utf-8"))
        save(backup["menu"], backup.get("specials"))
        print("Ripristinato il menu dal backup", arg("--rollback"))
        return

    draft_path, draft = load_draft()
    mode = draft.get("mode", "default")
    new = build_items(draft)
    live = get_row()
    check_ids(new, live["menu"], mode)

    if "--preview" in sys.argv:
        preview(new, draft_path, mode)
        return

    show(new, live, mode)
    if "--go" not in sys.argv:
        print("\nControllo completato: niente è stato salvato. Per pubblicare: --go")
        return

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    (HERE / "backups").mkdir(exist_ok=True)
    backup = HERE / "backups" / f"menu_prima_di_{draft_path.stem}_{stamp}.json"
    io.open(backup, "w", encoding="utf-8").write(json.dumps(live, ensure_ascii=False, indent=1))
    print("\nBackup:", backup)

    menu = json.loads(json.dumps(live["menu"]))  # copy: keep `live` untouched for the checks below
    menu[mode] = {**menu[mode], **new}
    save(menu, live.get("specials"))

    after = get_row()
    ok = all(json.dumps(after["menu"][mode][c], sort_keys=True) == json.dumps(new[c], sort_keys=True) for c in KITCHEN)
    others = all(json.dumps(after["menu"][mode][k]) == json.dumps(live["menu"][mode][k]) for k in after["menu"][mode] if k not in KITCHEN)
    print("Pubblicato:", "OK" if ok else "ERRORE: verificare")
    print("Bar/cocktail/distillati invariati:", others)
    print("Menu hotel invariato:", mode == "sunday" or json.dumps(after["menu"]["sunday"]) == json.dumps(live["menu"]["sunday"]))
    print("Coperto e speciali invariati:", after["menu"].get("_coperto") == live["menu"].get("_coperto") and after.get("specials") == live.get("specials"))
    print(f"Per annullare: python menu_drafts/apply_menu.py --rollback \"{backup}\"")


if __name__ == "__main__":
    main()
