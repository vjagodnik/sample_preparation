"""Slike uz korake za dynatriax.py.

Tri izvora, ovim redom:
1. Vlastite fotografije: slike/<ključ koraka>.jpg (ili .png), npr. slike/aktuator.jpg, slike/aktuator_2.jpg.
   Ključ piše na dnu svakog koraka u programu.
2. Sheme nacrtane u ovoj datoteci
3. Isječci iz hardverskog priručnika, izravno iz prirucnik/hardware.pdf.
   Priručnik je zaštićen (Controls), pa je mapa prirucnik/ u .gitignore i ne ide na GitHub.
"""
import re
from pathlib import Path

import streamlit as st

OVDJE = Path(__file__).resolve().parent
FOTO = OVDJE / "slike"
PDF = OVDJE / "prirucnik" / "hardware.pdf"

# Isječci: stranica u PDF-u, pravokutnik (točke)
ISJECCI = {
    "cdc": (40, (60, 478, 536, 727)),
    "receiver": (45, (60, 83, 526, 433)),
    "celija": (37, (172, 459, 508, 746)),
    "loadcell": (37, (60, 84, 526, 432)),
    "pwp": (39, (98, 98, 508, 328)),
    "ram": (47, (76, 110, 510, 612)),
    "panel": (48, (70, 72, 533, 438)),
    "solenoid": (48, (70, 476, 535, 740)),
    "baza": (49, (60, 112, 545, 605)),
}
BAZA = ("Tlocrt baze ćelije (Fig. 3-21): CP vod, PWP blok, BP solenoid",
        "Plan of the cell base (Fig. 3-21): CP line, PWP block, BP solenoid")
PWP = ("Blok PWP senzora (Fig. 3-7)", "PWP transducer block (Fig. 3-7)")
PANEL = ("Zidni panel (Fig. 3-19): A, B = CP; C, D = BP; E = dovod vode",
         "Wall panel (Fig. 3-19): A, B = CP; C, D = BP; E = water inlet")
CP = ("Air receiver (Fig. 3-15): CP priključak je 13b", "Air receiver (Fig. 3-15): the CP port is 13b")
BP = ("Air receiver (Fig. 3-15): BP priključak je 13c", "Air receiver (Fig. 3-15): the BP port is 13c")
CEL = ("Triaksijalna ćelija (Fig. 3-4): 3a donji dio, 3b gornji dio", "Triaxial cell (Fig. 3-4): 3a bottom part, 3b top part")

# ključ koraka -> [(isječak, (hr, en))]
PRIRUCNIK = {
    "racunalo": [("cdc", ("CDC modul (Fig. 3-9)", "CDC module (Fig. 3-9)"))],
    "cp_odspoji": [("receiver", CP)], "cp_vrati": [("receiver", CP)],
    "bp_odspoji": [("receiver", BP)], "bp_vrati": [("receiver", BP)],
    "celija_stol": [("celija", CEL)], "celija_skini": [("celija", CEL)], "celija_vrh": [("celija", CEL)], "celija_okvir": [("celija", CEL)],
    "pwp_postavi": [("pwp", PWP), ("baza", BAZA)],
    "pwp_priprema": [("solenoid", ("Spajanje solenoidnog ventila (Fig. 3-20)", "Connecting the solenoid valve (Fig. 3-20)")),
           ("panel", PANEL)],
    "ispiranje": [("baza", BAZA)],
    "pwp_vijak": [("pwp", PWP)], "pwp_punjenje": [("pwp", PWP)], "pwp_zatvori": [("pwp", PWP)],
    "loadcell_nula": [("loadcell", ("Load cell (Fig. 3-3)", "Load cell (Fig. 3-3)"))],
    "klip_gore": [("loadcell", ("Load cell (Fig. 3-3)", "Load cell (Fig. 3-3)"))],
    "klip_dolje": [("loadcell", ("Load cell (Fig. 3-3)", "Load cell (Fig. 3-3)"))],
    "aktuator": [("ram", ("Spoj klipa i load cella (Fig. 3-18)", "Ram connection to the load cell (Fig. 3-18)"))],
    "punjenje": [("panel", PANEL)], "ventili_101": [("panel", PANEL)],
    "cp_ventil_zatvori": [("baza", BAZA)], "cp_podigni": [("baza", BAZA)], "cp_spusti": [("baza", BAZA)], "cp_ventil_otvori": [("baza", BAZA)],
    "co2": [("baza", BAZA)], "voda": [("baza", BAZA)],
}

PLAVA, SIVA, CRNA = "#1f6fb2", "#c3c8cd", "#22282e"


def _svg(w, h, sadrzaj):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="Helvetica, Arial, sans-serif"><rect width="{w}" height="{h}" fill="#ffffff"/>{sadrzaj}</svg>')


def _txt(x, y, s, vel=15, sidro="middle", boja=CRNA, deb="normal"):
    return f'<text x="{x}" y="{y}" font-size="{vel}" text-anchor="{sidro}" fill="{boja}" font-weight="{deb}">{s}</text>'


def ventili(polozaj, jezik, strana=None):
    """Shema tri ventila na zidnom panelu: cilindar - spremnik - ćelija."""
    a, b, c = polozaj
    boja = lambda v: PLAVA if v else SIVA
    cij = lambda x1, y1, x2, y2, v: f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{boja(v)}" stroke-width="9"/>'
    s = cij(60, 170, 220, 170, a) + cij(220, 60, 220, 170, b) + cij(220, 170, 380, 170, c)
    for x, y, v in ((130, 170, a), (220, 108, b), (310, 170, c)):
        s += (f'<circle cx="{x}" cy="{y}" r="21" fill="{PLAVA if v else "#ffffff"}" stroke="{PLAVA if v else "#7d868e"}" '
              f'stroke-width="3"/>' + _txt(x, y + 8, v, 22, boja="#ffffff" if v else CRNA, deb="bold"))
    n = (("zračno-vodeni", "cilindar"), "spremnik vode", ("triaksijalna", "ćelija")) if jezik == 0 else \
        (("air/water", "cylinder"), "water tank", ("triaxial", "cell"))
    s += _txt(220, 48, n[1])
    for x, (p, q) in ((70, n[0]), (370, n[2])):
        s += _txt(x, 212, p) + _txt(x, 230, q)
    s += _txt(220, 262, ("1 = otvoreno, 0 = zatvoreno", "1 = open, 0 = closed")[jezik], 14, boja="#4d565e")
    if strana:
        s += _txt(220, 22, strana[jezik], 15, deb="bold")
    return _svg(440, 275, s)


def perkolacija(medij, jezik):
    """Smjer toka: stražnji PWP vod (dno uzorka) -> uzorak -> gornja kapa -> BP vod."""
    co2 = medij == "co2"
    b = "#b5651d" if co2 else PLAVA
    ime = "CO2" if co2 else ("voda", "water")[jezik]
    s = ('<defs><marker id="m" markerWidth="5" markerHeight="5" refX="2.5" refY="2.5" orient="auto">'
         f'<path d="M0,0 L5,2.5 L0,5 Z" fill="{b}"/></marker></defs>')
    s += '<rect x="130" y="40" width="200" height="240" fill="#eef4f9" stroke="#7d868e" stroke-width="3"/>'
    s += '<rect x="110" y="280" width="240" height="46" fill="#dfe3e6" stroke="#7d868e" stroke-width="3"/>'
    s += '<rect x="190" y="110" width="80" height="140" fill="#e3cfa4" stroke="#8c7440" stroke-width="2"/>'
    s += '<rect x="184" y="90" width="92" height="20" fill="#aab2b9"/><rect x="184" y="250" width="92" height="30" fill="#aab2b9"/>'
    linija = f'fill="none" stroke="{b}" stroke-width="5"'
    s += f'<path d="M30,303 L230,303 L230,262" {linija} marker-end="url(#m)"/>'
    s += f'<path d="M230,236 L230,132" {linija} stroke-dasharray="11 8" marker-end="url(#m)"/>'
    s += f'<path d="M276,100 L302,100 L302,303 L428,303" {linija} marker-end="url(#m)"/>'
    s += _txt(54, 270, ("stražnji", "back")[jezik]) + _txt(54, 288, ("PWP vod", "PWP line")[jezik])
    s += _txt(54, 334, ime, 17, boja=b, deb="bold")
    s += _txt(402, 288, ("BP vod", "BP line")[jezik])
    s += _txt(230, 78, ("gornja kapa", "top cap")[jezik], 14) + _txt(230, 350, ("baza ćelije", "cell base")[jezik], 14)
    return _svg(460, 362, s)


def slojevi_svg(popis, H, ugradeno, jezik):
    """popis: (sloj, Un, visina do vrha); boja = ugrađeno, okvir = sljedeći sloj."""
    v, dno, x0, sir = 300, 325, 90, 130
    s, preth = "", 0.0
    for i, _, h in popis:
        y1, y0 = dno - h / H * v, dno - preth / H * v
        je, sad = i <= ugradeno, i == ugradeno + 1
        s += (f'<rect x="{x0}" y="{y1:.1f}" width="{sir}" height="{y0 - y1:.1f}" '
              f'fill="{"#d9be86" if je else "#e6f0f9" if sad else "#ffffff"}" stroke="{PLAVA if sad else "#9aa2a9"}" '
              f'stroke-width="{3 if sad else 1}"/>')
        if len(popis) <= 20 or sad:
            s += _txt(x0 - 12, (y0 + y1) / 2 + 5, i, 13, "end", deb="bold" if sad else "normal")
            s += _txt(x0 + sir + 12, y1 + 5, f"{h:.2f} mm", 13, "start", deb="bold" if sad else "normal")
        preth = h
    s += f'<line x1="{x0 - 5}" y1="{dno}" x2="{x0 + sir + 5}" y2="{dno}" stroke="{CRNA}" stroke-width="3"/>'
    return _svg(330, 345, s)


DESNO = ("Desna strana panela (BP)", "Right-hand side of the panel (BP)")
SHEME = {
    "pwp_priprema": lambda j: ventili((0, 1, 1), j, DESNO),
    "punjenje": lambda j: ventili((0, 1, 1), j),
    "ventili_101": lambda j: ventili((1, 0, 1), j),
    "co2": lambda j: perkolacija("co2", j),
    "voda": lambda j: perkolacija("voda", j),
}
ZAVRSNA = {"voda": lambda j: ventili((1, 0, 1), j, DESNO)}


@st.cache_data(show_spinner=False)
def isjecak(ime, vrijeme):
    import pymupdf
    str_, okvir = ISJECCI[ime]
    with pymupdf.open(PDF) as d:
        return d[str_ - 1].get_pixmap(dpi=150, clip=pymupdf.Rect(okvir)).tobytes("png")


def fotografije(kljuc):
    if not FOTO.exists():
        return []
    uz = re.compile(rf"{re.escape(kljuc)}(_\d+)?\.(jpe?g|png)", re.I)
    return sorted(f for f in FOTO.iterdir() if uz.fullmatch(f.name))


def ima(kljuc):
    return bool(fotografije(kljuc)) or kljuc in SHEME or (kljuc in PRIRUCNIK and PDF.exists())


def prikazi(kljuc, jezik):
    for f in fotografije(kljuc):
        st.image(str(f), width="stretch")
    if kljuc in SHEME:
        st.image(SHEME[kljuc](jezik), width="stretch")
    if kljuc in ZAVRSNA:
        st.image(ZAVRSNA[kljuc](jezik), caption=("Završni položaj ventila", "Final valve position")[jezik], width="stretch")
    if PDF.exists():
        for ime, opis in PRIRUCNIK.get(kljuc, []):
            try:
                st.image(isjecak(ime, PDF.stat().st_mtime), caption=opis[jezik], width="stretch")
            except Exception as e:  # bez pymupdf ili s drugim PDF-om program i dalje radi
                st.caption(f"{opis[jezik]}: {type(e).__name__}")
