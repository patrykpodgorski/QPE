import streamlit as st

from logika import DANE, oblicz, wiersz

st.set_page_config(page_title="Quick Price Estimator", layout="centered")


def nazwy(tabela):
    return [r[0] for r in DANE[tabela]]


def liczba(kol, etykieta, wartosc, **kw):
    return kol.number_input(etykieta, min_value=kw.pop("min_value", 0.0),
                            value=None if wartosc is None else float(wartosc), **kw)


st.title("Deep Drawing: should cost")
d = {}
a, b = st.columns(2)
d["qty"] = a.number_input("Ilość roczna", min_value=1, value=None, step=1000)
d["sop"] = b.selectbox("SOP", list(range(2026, 2036)))

st.subheader("Materiał")
a, b, c = st.columns([2, 1, 1])
d["material"] = a.selectbox("Surowiec", nazwy("tMaterialy"), index=None)
cena = wiersz("tMaterialy", d["material"])[1] if d["material"] else None
d["price"] = liczba(b, "Cena [EUR/kg]", cena, key=f"cena_{d['material']}")
d["volume"] = liczba(c, "Objętość [mm³]", None)
a, b, c = st.columns(3)
d["thickness"] = a.selectbox("Grubość blachy", nazwy("tGrubosci"), index=None)
d["diameter"] = liczba(b, "Średnica [mm]", None)
d["height"] = liczba(c, "Wysokość [mm]", None)
a, b = st.columns(2)
d["net"] = liczba(a, "Waga netto [g] (puste = z objętości)", None)
d["gross"] = liczba(b, "Waga brutto [g] (puste = z wymiarów)", None)

st.subheader("Produkcja")
a, b = st.columns(2)
d["location"] = a.selectbox("Lokalizacja", nazwy("tLokalizacje"), index=None)
stawka = wiersz("tLokalizacje", d["location"])[1] if d["location"] else None
skoki = wiersz("tGrubosci", d["thickness"])[1] if d["thickness"] else None
d["labor"] = liczba(a, "Stawka pracy [EUR/h]", stawka, key=f"lhr_{d['location']}")
d["operators"] = liczba(a, "Operator-maszyna", 1, min_value=0.1)
d["stroke"] = liczba(a, "Skoki na minutę", skoki, key=f"skok_{d['thickness']}")
d["scrap"] = liczba(a, "Braki [%]", 1)
d["deburring"] = b.toggle("Gratowanie")
d["cleaning"] = b.toggle("Mycie")
d["coating"] = b.selectbox("Powłoka", nazwy("tPowloki"))

st.subheader("Narzuty i zysk")
a, b = st.columns(2)
d["other"] = liczba(a, "Inne koszty [EUR/100]", 0)
d["mat_oh"] = liczba(b, "Narzut materiałowy [%]", 5)
d["mfg_oh"] = liczba(a, "Narzut produkcyjny [%]", 10)
d["sga"] = liczba(b, "SG&A [%]", 10)
d["profit"] = liczba(a, "Zysk [%] (puste = wg ilości)", None)

opcjonalne = {"net", "gross", "profit"}
wymagane_dodatnie = ["qty", "price", "volume", "height", "labor", "stroke"]
brak = any(v is None for k, v in d.items() if k not in opcjonalne)

st.divider()
if brak or any(not d[k] for k in wymagane_dodatnie):
    st.info("Uzupełnij pola, aby zobaczyć cenę.")
else:
    try:
        w = oblicz(d)
    except ValueError as blad:
        st.error(str(blad))
    else:
        a, b, c = st.columns(3)
        a.metric("Materiał [EUR/100]", f"{w['material']:.2f}")
        b.metric("Produkcja [EUR/100]", f"{w['produkcja']:.2f}")
        c.metric("Cena EXW [EUR/100]", f"{w['cena']:.2f}")
        st.caption(f"Netto {w['netto']} g, brutto {w['brutto']:.2f} g, zysk {w['zysk_proc']}%")
        st.table({"Pozycja": list(w["rocznie"]),
                  "EUR/rok": [f"{v:,.0f}" for v in w["rocznie"].values()]})
