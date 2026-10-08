"""Aggiunge il portoghese (pt) ai testi del menu live su Supabase, dove manca.

  python menu_drafts/add_portuguese.py         controllo: mostra cosa aggiungerebbe (non salva nulla)
  python menu_drafts/add_portuguese.py --go    salva (con backup in menu_drafts/backups/)

Usa le traduzioni in menu_drafts/portoghese.json ("contenuti", chiave = testo italiano).
Non tocca testi che hanno già il portoghese. Rieseguibile: utile se qualcuno modifica un piatto
e il portoghese manca. Alla fine elenca i testi ancora senza portoghese.
"""
import datetime, io, json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import apply_menu as am  # noqa: E402

PT = json.load(io.open(am.HERE / "portoghese.json", encoding="utf-8"))["contenuti"]


def fill(d, added, missing, where):
    """d is a language dict like {it, en, ...}."""
    if not isinstance(d, dict) or len(d) < 2 or not d.get("it") or d.get("pt"):
        return
    if d["it"] in PT:
        d["pt"] = PT[d["it"]]
        added.append((where, d["it"], d["pt"]))
    else:
        missing.append((where, d["it"]))


def main():
    row = am.get_row()
    menu = json.loads(json.dumps(row["menu"]))
    specials = json.loads(json.dumps(row.get("specials") or {}))
    added, missing = [], []
    for mode in ("default", "sunday"):
        for cat, items in menu.get(mode, {}).items():
            if isinstance(items, list):
                for i in items:
                    fill(i.get("name"), added, missing, f"{mode}/{cat}")
                    fill(i.get("description"), added, missing, f"{mode}/{cat}")
    cop = menu.get("_coperto") or {}
    fill(cop.get("text"), added, missing, "coperto")
    fill(cop.get("suffix"), added, missing, "coperto")
    for mode, items in specials.items():
        for s in items if isinstance(items, list) else []:
            fill(s.get("name"), added, missing, f"specials/{mode}")
            fill(s.get("description"), added, missing, f"specials/{mode}")

    print(f"Testi a cui aggiungere il portoghese: {len(added)}")
    for where, it, pt in added[:12]:
        print(f"   {where}: {it}  ->  {pt}")
    if len(added) > 12:
        print(f"   ... e altri {len(added) - 12}")
    print(f"Testi ancora senza traduzione: {len(missing)}")
    for where, it in missing:
        print(f"   {where}: {it}")

    if "--go" not in sys.argv or not added:
        print("\nNiente salvato." + (" Per salvare: --go" if added else ""))
        return
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    (am.HERE / "backups").mkdir(exist_ok=True)
    backup = am.HERE / "backups" / f"menu_prima_del_portoghese_{stamp}.json"
    io.open(backup, "w", encoding="utf-8").write(json.dumps(row, ensure_ascii=False, indent=1))
    am.save(menu, specials)
    after = am.get_row()
    print("\nBackup:", backup)
    print("Salvato:", json.dumps(after["menu"], sort_keys=True) == json.dumps(menu, sort_keys=True)
          and json.dumps(after.get("specials"), sort_keys=True) == json.dumps(specials, sort_keys=True))
    print(f"Per annullare: python menu_drafts/apply_menu.py --rollback \"{backup}\"")


if __name__ == "__main__":
    main()
