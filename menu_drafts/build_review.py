"""Crea il foglio di revisione dei testi della bozza (nome + descrizione in 8 lingue).

  python menu_drafts/build_review.py   ->  menu_drafts/revisione_<bozza>.html
"""
import html, io, json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import apply_menu as am  # noqa: E402

EU = {1: "Glutine", 2: "Crostacei", 3: "Uova", 4: "Pesce", 5: "Arachidi", 6: "Soia", 7: "Latte", 8: "Frutta a guscio",
      9: "Sedano", 10: "Senape", 11: "Sesamo", 12: "Solfiti", 13: "Lupini", 14: "Molluschi"}
LANGS = [("it", "Italiano"), ("en", "English"), ("es", "Español"), ("fr", "Français"), ("de", "Deutsch"),
         ("pt", "Português"), ("zh", "中文"), ("ja", "日本語")]
e = html.escape


def main():
    path, d = am.load_draft()
    rows = []
    for key in am.KITCHEN:
        rows.append(f"<h2>{am.LABELS[key]}</h2>")
        for it in d["categories"][key]:
            al = ", ".join(f"{n} {EU[n]}" for n in it.get("eu", [])) or "nessuno"
            extra = " · " + ", ".join(it["extra"]) if it.get("extra") else ""
            if it.get("frozen"):
                extra += " · * contiene un ingrediente surgelato"
            trs = "".join(f'<tr><th>{name}</th><td class="n">{e(it["name"].get(code, ""))}</td>'
                          f'<td>{e((it.get("description") or {}).get(code, ""))}</td></tr>' for code, name in LANGS)
            rows.append(f'<section><div class="hd"><b>{e(it["name"]["it"])}</b>'
                        f'<span>€{it["price"]} · allergeni: {e(al)}{e(extra)}</span></div><table>{trs}</table></section>')
    menus = " e ".join(am.MODE_LABELS.get(m, m) for m in am.modes_of(d))
    page = f"""<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Revisione {e(path.stem.replace('_', ' '))}</title><style>
body{{font:14px/1.45 system-ui,-apple-system,'Segoe UI',sans-serif;color:#261f20;background:#fbf8f8;margin:0;padding:24px 20px 60px}}
main{{max-width:1100px;margin:0 auto}} h1{{font-family:Georgia,serif;margin:0 0 4px}} p.sub{{color:#6e6264;margin:0 0 18px}}
h2{{font-family:Georgia,serif;border-bottom:1px solid #eadfe0;padding-bottom:6px;margin:30px 0 12px;color:#b23d3d}}
section{{background:#fff;border:1px solid #eadfe0;border-radius:10px;padding:12px 14px;margin-bottom:12px;break-inside:avoid}}
.hd{{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:8px}} .hd span{{color:#6e6264;font-size:13px}}
table{{width:100%;border-collapse:collapse}} th{{text-align:left;width:92px;color:#6e6264;font-weight:600;font-size:12px;vertical-align:top;padding:5px 8px 5px 0}}
td{{padding:5px 8px;border-top:1px solid #f1e9e9;vertical-align:top}} td.n{{width:34%;font-weight:500}}
@media print{{body{{background:#fff;padding:0}} section{{border-color:#ccc}}}}
</style></head><body><main><h1>{e(path.stem.replace('_', ' ').capitalize())}: revisione testi</h1>
<p class="sub">{sum(len(v) for v in d['categories'].values())} piatti · nome e descrizione in 8 lingue · menu: {e(menus)}. Le modifiche vanno fatte in menu_drafts/{e(path.name)}.</p>
{''.join(rows)}</main></body></html>"""
    out = am.HERE / f"revisione_{path.stem}.html"
    io.open(out, "w", encoding="utf-8").write(page)
    print("Revisione:", out)


if __name__ == "__main__":
    main()
