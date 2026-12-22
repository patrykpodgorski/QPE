"""Deep Drawing (Customizable): obliczenia przeniesione z formularza VBA."""
import json
from datetime import date
from pathlib import Path

DANE = json.loads(Path(__file__).with_name("dane.json").read_text(encoding="utf-8"))


def wiersz(tabela, klucz):
    return next(r for r in DANE[tabela] if str(r[0]).strip() == str(klucz).strip())


def prog(tabela, qty):
    wynik = 0
    for od, wartosc in DANE[tabela]:
        if qty >= od:
            wynik = wartosc
    return wynik


def oblicz(d):
    qty = d["qty"]
    _, _, gestosc, zlom = wiersz("tMaterialy", d["material"])
    _, _, mhr, t = wiersz("tGrubosci", d["thickness"])
    _, _, adj, press = wiersz("tLokalizacje", d["location"])
    if adj is None or press is None:
        raise ValueError(f"Brak współczynników wykorzystania dla: {d['location']}")
    gestosc, zlom, mhr, t = (round(x, 2) for x in (gestosc, zlom, mhr, t))
    labor, price = d["labor"], d["price"]

    infl = 1.025 ** max(0, d["sop"] - date.today().year)
    net = round(d["net"] or d["volume"] * 0.001 * gestosc, 2)
    gross = d["gross"]
    if not gross:
        dia, h = round(d["diameter"], 2), round(d["height"], 2)
        gross = round((dia * dia + 4 * dia * h) / 100 * t / 10 * gestosc, 2)
        if gross > 100:
            gross /= 1.02
            if gross > 70:
                gross /= 1.01
    gross = round(gross, 2)
    if net > gross:
        raise ValueError(f"Waga netto ({net} g) jest większa niż brutto ({gross} g).")

    mat = (gross / 1000 * price * 100 - (gross - net) / 1000 * zlom * 100) * infl
    mat_oh = d["mat_oh"] / 100 * mat
    mat += mat_oh

    output = d["stroke"] * 60 * 0.8 * adj
    stawka_powl = round(wiersz("tPowloki", d["coating"])[1], 2)
    coating = min(stawka_powl * (1.2 if net > 50 else 0.7) / (1000 / net) * 100, 20)
    if 0 < coating < 0.2:
        coating = 0.2
    seria = prog("tSerie", qty) or qty
    setup = (mhr + labor * 1.5) * 8 / seria * 100
    deburr = clean = 0
    if d["deburring"]:
        deburr = max(0.25, (30 + labor / 2) / (150 / (net / 1000) / 100))
    if d["cleaning"]:
        clean = max(0.15, (40 + labor / 5) / (250 / (net / 1000) / 100))

    base = (labor / d["operators"] / output * 100
            + mhr * press / output * adj * 100
            + deburr * press + clean * adj
            + 1.5 - (500 - net) / 1000 * press)
    mfg_oh = d["mfg_oh"] / 100 * (base + setup)
    prod = ((base + setup + d["scrap"] / 100 * base + mfg_oh + coating * adj)
            * infl * prog("tIlosc", qty))

    zysk_proc = prog("tZysk", qty) if d["profit"] is None else d["profit"]
    sga = d["sga"] / 100 * (mat + prod)
    zysk = zysk_proc / 100 * (mat + prod)
    return {
        "material": mat, "produkcja": prod,
        "cena": mat + prod + sga + zysk + d["other"],
        "netto": net, "brutto": gross, "zysk_proc": zysk_proc,
        "rocznie": {k: v / 100 * qty for k, v in [
            ("Inne koszty", d["other"]), ("Narzut materiałowy", mat_oh),
            ("Narzut produkcyjny", mfg_oh), ("SG&A", sga), ("Zysk", zysk)]},
    }
