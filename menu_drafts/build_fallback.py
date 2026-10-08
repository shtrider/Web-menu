"""Scrive il menu di riserva (fallback) dentro le pagine del menu.

Le pagine mostrano questo menu se Supabase non risponde. Il fallback è il menu
completo (cucina + bar) di Borgo e Hotel.

  python menu_drafts/build_fallback.py            menu live + bozza (com'è dopo la pubblicazione)
  python menu_drafts/build_fallback.py --live     solo il menu live, così com'è adesso
  python menu_drafts/build_fallback.py --check    mostra cosa scriverebbe, senza modificare file

Pagine aggiornate: index.html (Borgo + Hotel), menuborgo_qr.html (Borgo + Hotel, la domenica
usa l'Hotel), menuborgo_sito.html (solo Borgo). Rieseguire dopo ogni cambio importante del menu.
"""
import datetime, io, json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import apply_menu as am  # noqa: E402

ROOT = am.ROOT
START = "// FALLBACK MENU START"
END = "// FALLBACK MENU END"
PAGES = {
    "index.html": ["default", "sunday"],
    "menuborgo_qr.html": ["default", "sunday"],
    "menuborgo_sito.html": ["default"],
}
VAR = {"default": "defaultMenu", "sunday": "sundayMenu"}


def js_object(section):
    """One category per key, one item per line: readable diffs, valid JS."""
    lines = ["{"]
    keys = list(section.keys())
    for n, cat in enumerate(keys):
        val = section[cat]
        comma = "," if n < len(keys) - 1 else ""
        if isinstance(val, list):
            lines.append(f"  {json.dumps(cat)}: [")
            for k, item in enumerate(val):
                sep = "," if k < len(val) - 1 else ""
                lines.append("    " + json.dumps(item, ensure_ascii=False).replace("</", "<\\/") + sep)
            lines.append("  ]" + comma)
        else:
            lines.append(f"  {json.dumps(cat)}: " + json.dumps(val, ensure_ascii=False).replace("</", "<\\/") + comma)
    lines.append("}")
    return "\n".join(lines)


def block(menu, modes, source):
    stamp = datetime.date.today().isoformat()
    out = [f"{START} — generato da menu_drafts/build_fallback.py il {stamp} ({source}). Non modificare a mano."]
    for mode in modes:
        out.append(f"const {VAR[mode]} = {js_object(menu[mode])};")
    out.append(END)
    return "\n".join(out)


def replace_region(src, new_block, modes, page):
    if START in src:
        return re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: new_block, src, count=1, flags=re.S)
    # First run: replace the hand-written defaultMenu (and sundayMenu) literals.
    start = src.index("const defaultMenu = {")
    last_var = "const sundayMenu = {" if "const sundayMenu = {" in src and "sunday" in modes and page == "index.html" else "const defaultMenu = {"
    end = src.index("\n};", src.index(last_var)) + len("\n};")
    return src[:start] + new_block + src[end:]


def main():
    row = am.get_row()
    if "--live" in sys.argv:
        menu, source = row["menu"], "menu live"
    else:
        draft_path, draft = am.load_draft()
        menu, source = am.merged_menu(row["menu"], draft), f"menu live + bozza {draft_path.stem}"

    for page, modes in PAGES.items():
        path = ROOT / page
        src = io.open(path, encoding="utf-8", newline="").read()
        eol = "\r\n" if "\r\n" in src else "\n"
        new = replace_region(src, block(menu, modes, source).replace("\n", eol), modes, page)
        kb = len(new.encode("utf-8")) // 1024
        counts = ", ".join(f"{am.MODE_LABELS[m]}: {sum(1 for c in am.KITCHEN for i in menu[m].get(c, []) if i.get('type') != 'subcategory')} piatti" for m in modes)
        if "--check" in sys.argv:
            print(f"{page}: {kb} KB dopo l'aggiornamento ({counts})")
            continue
        io.open(path, "w", encoding="utf-8", newline="").write(new)
        print(f"{page}: aggiornato, {kb} KB ({counts})")


if __name__ == "__main__":
    main()
