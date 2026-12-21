"""Priprema uzorka za ispitivanje u Dynatriaxu / Dynatriax specimen preparation.

Pokretanje:  streamlit run dynatriax.py

Koraci prate dokument "Start the PC", dopunjen ispravkama.
Koraci se numeriraju redom (1, 2, 3 ...) prema odabranom materijalu i metodi.
Interni ključ koraka (npr. "aktuator") ne mijenja se i koristi se za fotografije: slike/aktuator.jpg.
Tekst i redoslijed koraka mijenjaju se samo u popisu KORACI.
Slike uz korake su u slike.py (tamo piše i kako dodati vlastite fotografije).
Zapisnik se sprema u mapu logs/ pokraj programa, u datoteku <naziv>.txt.
"""
import json
import math
import re
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

import slike

VERZIJA = "0.5.0"
MAPA = Path(__file__).resolve().parent / "logs"
ZONA = ZoneInfo("Europe/Zagreb")

# ---------------------------------------------------------------------------
# KORACI
# Stavka: (oznaka, hrvatski, engleski) ili (oznaka, hrvatski, engleski, sekunde)
# za mjerač vremena. "uvjet" određuje kada se korak prikazuje.
# ---------------------------------------------------------------------------
FAZE = {
    "A": ("Pokretanje i nuliranje CP / BP", "Start-up and CP / BP zeroing"),
    "B": ("Ćelija i PWP senzor", "Cell and PWP transducer"),
    "C": ("Priprema uzorka", "Sample preparation"),
    "D": ("Zatvaranje i punjenje ćelije", "Closing and filling the cell"),
    "E": ("Perkolacija", "Percolation"),
    "F": ("Saturacija", "Saturation"),
}


def pijesak(v):
    return v.get("materijal") == "pijesak"


def glina(v):
    return v.get("materijal") == "glina"


def podsabijanje(v):
    return pijesak(v) and v.get("metoda") == "podsabijanje"


def pluvijacija(v):
    return pijesak(v) and v.get("metoda") in ("suha", "mokra")


def korak(k, faza, hr, en, stavke=(), vrsta="popis", uvjet=None):
    # podkoraci se označavaju redom a, b, c ...
    stavke = [(chr(97 + i),) + tuple(x[1:]) for i, x in enumerate(stavke)]
    return dict(k=k, faza=faza, naslov=(hr, en), stavke=stavke,
                vrsta=vrsta, uvjet=uvjet or (lambda v: True))


def jedan(k, faza, hr, en, uvjet=None):
    """Korak s jednom radnjom: potvrđuje se izravno gumbom za dalje."""
    k = korak(k, faza, hr, en, [("", hr, en)], "jedan", uvjet)
    k["stavke"] = [("", hr, en)]
    return k


KORACI = [
    korak("racunalo", "A", "Pokreni računalo i CDC modul", "Start the PC and the CDC module", [
        ("a", "Pokreni računalo", "Start the PC"),
        ("b", "Uključi CDC modul (prekidač iza uređaja)", "Start the CDC module (switch behind the machine)"),
        ("c", "Pričekaj najmanje 1 minutu", "Wait for at least 1 minute", 60),
    ]),
    jedan("softver", "A", "Otvori Dynatriax softver", "Open the Dynatriax software"),
    jedan("realtime", "A", "Klikni na Real-time display", "Click on Real-time display"),
    jedan("cp_odspoji", "A", "Odspoji vod koji ide na CP senzor na malom kompresoru",
          "Unplug the line going to the CP transducer on the small compressor"),
    jedan("cp_nula", "A", "Nuliraj CP senzor", "Zero the CP transducer"),
    jedan("cp_vrati", "A", "Vrati CP vod na senzor na malom kompresoru",
          "Reconnect the CP line to the transducer on the small compressor"),
    jedan("bp_odspoji", "A", "Odspoji vod koji ide na BP senzor na malom kompresoru",
          "Unplug the line going to the BP transducer on the small compressor"),
    jedan("bp_nula", "A", "Nuliraj BP senzor", "Zero the BP transducer"),
    jedan("bp_vrati", "A", "Vrati BP vod na senzor na malom kompresoru",
          "Reconnect the BP line to the transducer on the small compressor"),

    jedan("celija_stol", "B", "Postavi triaksijalnu ćeliju na pomični stol", "Place the triaxial cell on the movable desk"),
    jedan("celija_skini", "B", "Skini gornji dio triaksijalne ćelije", "Remove the top part of the triaxial cell"),
    korak("spojevi", "B", "Jesu li spojevi ćelije čisti?", "Are the cell connections clean?", [
        ("a", "Očisti O-ringove", "Clean the O-rings"),
    ], "pitanje"),
    korak("postolja", "B", "Odgovara li promjer donjeg i gornjeg postolja planiranom ispitivanju?",
          "Does the diameter of the bottom and top pedestal match the planned test?", [
        ("a", "Zamijeni donje postolje", "Switch the base pedestal"),
        ("b", "Zamijeni gornju kapu", "Switch the top cap"),
    ], "pitanje"),
    jedan("pwp_postavi", "B", "Postavi PWP senzor na donji dio triaksijalne ćelije",
          "Place the PWP transducer on the bottom part of the triaxial cell"),
    korak("pwp_priprema", "B", "Priprema za nuliranje PWP senzora", "Zero offset of the PWP transducer", [
        ("a", "Spoji liniju s BP solenoidnim ventilom", "Connect the line with the BP solenoid valve"),
        ("b", "Otvori Manual control u softveru", "Open Manual control in the software"),
        ("c", "U BP dijelu klikni na opciju Bypass", "In the BP part, click on the Bypass option"),
        ("d", "Zidni panel, desna strana: ventili u položaj **0 - 1 - 1**",
         "Wall panel, right-hand side: valves to position **0 - 1 - 1**"),
        ("e", "Klikni na S2 da se uključi (zeleno svjetlo)", "Click on S2 to turn it on (green light)"),
    ]),
    korak("ispiranje", "B", "Ispiranje kroz donji porozni kamen", "Flushing through the bottom porous stone", [
        ("a", "Otvori prednji i stražnji ventil PWP senzora", "Open the front and back valves of the PWP transducer"),
        ("b", "Voda izlazi kroz donji porozni kamen", "Water comes out through the bottom porous stone"),
        ("c", "Zatvori sve ventile", "Close all the valves"),
    ]),
    jedan("pwp_vijak", "B", "Otvori vijak na vrhu PWP senzora", "Open the screw on the top of the PWP transducer"),
    korak("pwp_punjenje", "B", "Punjenje PWP senzora", "Filling the PWP transducer", [
        ("a", "Otvori ventil bliži BP solenoidu i napuni PWP senzor",
         "Open the valve closer to the BP solenoid to fill the PWP transducer"),
        ("b", "Kada je senzor pun, zatvori ventil", "When filled, close the valve"),
        ("c", "Zatvori S2 u Manual control", "Close S2 in Manual control"),
    ]),
    jedan("pwp_nula", "B", "Nuliraj PWP senzor", "Zero the PWP transducer"),
    korak("pwp_zatvori", "B", "Zatvaranje PWP senzora", "Closing the PWP transducer", [
        ("a", "Vrati gornji vijak na PWP senzor", "Return the top screw on the PWP transducer"),
        ("b", "Pritom polako otvaraj ventil bliži triaksijalnoj ćeliji, da se na senzoru ne stvori prevelik tlak",
         "Meanwhile slowly open the valve closer to the triaxial cell, so as not to build up too much pressure on the transducer"),
    ]),

    jedan("filtar_donji", "C", "Postavi filtar papir na porozni kamen", "Place the filter paper on the porous stone"),
    korak("materijal", "C", "Koju vrstu uzorka pripremaš?", "What type of sample are you preparing?", vrsta="materijal"),
    korak("glina_ugradnja", "C", "Ugradnja uzorka gline", "Placing the clay sample", [
        ("i", "Izreži uzorak rezačem", "Cut the sample with the cutter"),
        ("ii", "Postavi lateks membranu u vakuumski kalup", "Place the latex membrane into the vacuum mould"),
        ("iii", "Postavi uzorak gline na filtar na postolju ćelije",
         "Place the clay sample on the filter on the base of the triaxial cell"),
        ("iv", "Postavi vertikalne bočne drenove na uzorak", "Place the vertical side drains on the specimen"),
        ("v", "Navuci membranu raširenu vakuumom preko uzorka i otpusti vakuum",
         "Place the suctioned latex membrane over the clay sample and release the vacuum"),
    ], uvjet=glina),
    korak("membrana_kalup", "C", "Membrana i dvodijelni kalup", "Membrane and split mould", [
        ("i", "Postavi lateks membranu", "Place the latex membrane"),
        ("ii", "Postavi dvodijelni kalup", "Place the split mould"),
        ("iii", "Provjeri da membrana ne može ući u vakuumske vodove",
         "Make sure the membrane cannot penetrate into the vacuum lines"),
    ], uvjet=pijesak),
    korak("metoda", "C", "Metoda pripreme uzorka", "Sample preparation method", vrsta="metoda", uvjet=pijesak),
    korak("pluvijacija", "C", "Pluvijacija", "Pluviation", [
        ("a", "Uzorak je pripremljen", "The sample is prepared"),
    ], "u_izradi", pluvijacija),
    korak("proracun", "C", "Podsabijanje: proračun", "Undercompaction: calculation",
          vrsta="proracun", uvjet=podsabijanje),
    korak("slojevi", "C", "Podsabijanje: ugradnja slojeva", "Undercompaction: placing the layers",
          vrsta="slojevi", uvjet=podsabijanje),
    jedan("filtar_gornji", "C", "Postavi gornji filtar papir", "Place the top filter paper"),
    jedan("kapa", "C", "Postavi gornju kapu", "Place the top cap"),
    korak("kalup_skini", "C", "Skidanje kalupa", "Removing the mould", [
        ("i", "Podesi drenažnu cijev od gornje kape do triaksijalne ćelije",
         "Adjust the drainage tube from the top cap to the triaxial cell"),
        ("ii", "Postavi vakuumski rukavac na gornju kapu", "Place the vacuum sleeve on the top cap"),
        ("iii", "Pažljivo skini dvodijelni kalup", "Carefully remove the split mould"),
    ], uvjet=pijesak),

    jedan("klip_gore", "D", "Postavi klip mjerne ćelije u najviši položaj i učvrsti ga vijkom za blokadu",
          "Move the load cell piston to its highest position and secure it with the locking screw"),
    jedan("celija_vrh", "D", "Pažljivo postavi gornji dio ćelije na donji dio",
          "Carefully place the top part of the cell onto the bottom part"),
    jedan("klip_dolje", "D", "Pažljivo spusti klip s mjernom ćelijom u kontakt s uzorkom",
          "Carefully lower the piston with the load cell into contact with the sample"),
    jedan("loadcell_nula", "D", "U Real-time display nuliraj load cell", "Zero the load cell in Real-time display"),
    jedan("blokada_otpusti", "D", "Otpusti nosač za blokadu klipa", "Unlock the piston locking bracket"),
    jedan("celija_okvir", "D", "Postavi troosnu ćeliju na okvir", "Place the triaxial cell on the loading frame"),
    korak("punjenje", "D", "Punjenje triaksijalne ćelije", "Filling the triaxial cell", [
        ("a", "Napuni ćeliju vodom iz vodovoda, što više", "Fill the cell with tap water, as much as possible"),
        ("b", "Spoji vod vode iz spremnika", "Connect the water line from the tank"),
        ("c", "Otvori odzračni ventil na vrhu ćelije", "Open the bleed valve on the top of the cell"),
        ("d", "Ventili u položaj **0 - 1 - 1**", "Switch the valves to position **0 - 1 - 1**"),
        ("e", "Napuni ćeliju do vrha", "Fill the triaxial cell to the top"),
        ("f", "Zatvori odzračni ventil na vrhu ćelije", "Close the bleed valve on the top of the cell"),
    ]),
    jedan("cp_ventil_zatvori", "D", "Zatvori CP ventil na triaksijalnoj ćeliji", "Close the CP valve on the triaxial cell"),
    jedan("ventili_101", "D", "Ventili na zidnom panelu u položaj 1 - 0 - 1", "Valves on the wall panel to position 1 - 0 - 1"),
    korak("aktuator", "D", "Spajanje aktuatora i klipa", "Connecting the actuator and the piston", [
        ("a", "Fiksiraj bazu troosne ćelije za okvir", "Fix the base of the triaxial cell to the frame"),
        ("b", "Spusti aktuator do željene visine (ovisi o promjeru uzorka)",
         "Lower the actuator to the required height (depends on the sample diameter)"),
        ("c", "Tipkama na okviru dovedi aktuator i klip u spoj",
         "Bring the actuator and the piston together using the buttons on the frame"),
        ("d", "Spoji klip i aktuator vijkom. **Pazi na torziju!**",
         "Connect the piston and the actuator with the screw. **Watch out for torsion!**"),
    ]),
    korak("cp_podigni", "D", "Podizanje CP", "Raising the CP", [
        ("a", "U Manual control podigni CP na **15 kPa**", "In Manual control, raise the CP to **15 kPa**"),
        ("b", "Otvori CP ventil na triaksijalnoj ćeliji", "Open the CP valve on the triaxial cell"),
        ("c", "U Manual control podigni CP na **20 kPa**", "In Manual control, raise the CP to **20 kPa**"),
    ], uvjet=pijesak),

    korak("perkolacija_glina", "E", "Perkolacija: glina", "Percolation: clay", vrsta="prazno", uvjet=glina),
    korak("co2", "E", "Perkolacija CO2", "CO2 percolation", [
        ("1", "Spoji CO2 na stražnju stranu ćelije, na PWP vod", "Connect the CO2 to the back of the triaxial cell, on the PWP line"),
        ("2", "Spoji cijev na BP vod", "Connect the tube to the BP line"),
        ("3", "Otvori bocu CO2", "Open the CO2 tank"),
        ("4", "Otvori BP ventil", "Open the BP valve"),
        ("5", "**Polako** otvori stražnji PWP vod; poseban oprez pri otvaranju ventila",
         "**Slowly** open the back PWP line; take special care when opening the valve"),
        ("6", "Perkolacija CO2, 15 minuta", "CO2 percolation, 15 minutes", 15 * 60),
        ("7", "Zatvori bocu CO2", "Close the CO2 tank"),
        ("8", "Zatvori ventil stražnjeg PWP voda", "Close the back PWP line valve"),
        ("9", "Zatvori BP vod", "Close the BP line"),
    ], uvjet=pijesak),
    korak("voda", "E", "Perkolacija vode", "Water percolation", [
        ("1", "Spoji BP vod sa solenoidom na stražnji PWP vod", "Connect the BP line with the solenoid to the back PWP line"),
        ("2", "Otvori Manual control", "Open Manual control"),
        ("3", "Otvori BP vod", "Open the BP line"),
        ("4", "Prebaci na Bypass", "Switch to Bypass mode"),
        ("5", "Uključi S2", "Switch S2 on"),
        ("6", "Pričekaj da kroz uzorak prođe dovoljno vode", "Wait for enough water to come through the sample"),
        ("7", "Isključi S2", "Switch S2 off"),
        ("8", "Zatvori stražnji PWP ventil", "Close the back PWP valve"),
        ("9", "Zatvori BP ventil", "Close the BP valve"),
        ("10", "Uključi S2 i spoji BP solenoid na prednji BP vod",
         "Switch S2 on and connect the BP solenoid to the front BP line"),
        ("11", "Isključi S2", "Switch S2 off"),
        ("12", "Isključi opciju Bypass", "Switch the Bypass option off"),
        ("13", "Zidni panel, desna strana: ventili u položaj **1 - 0 - 1**",
         "Wall panel, right-hand side: valves to position **1 - 0 - 1**"),
    ], uvjet=pijesak),
    korak("cp_spusti", "F", "Spuštanje CP prije saturacije", "Lowering the CP before saturation", [
        ("a", "Zatvori CP ventil na triaksijalnoj ćeliji", "Close the CP valve on the triaxial cell"),
        ("b", "U Manual control spusti CP na **0 kPa**", "In Manual control, lower the CP to **0 kPa**"),
    ]),
    korak("new_test", "F", "Naziv pokusa i New test", "Test name and New test", [
        ("a", "U glavnom izborniku upiši naziv pokusa u Test name", "In the Main panel, enter the test name in Test name"),
        ("b", "Klikni New test", "Click New test"),
    ], "naziv"),
    korak("specimen_setup", "F", "Specimen Setup u Dynatriaxu", "Specimen Setup in Dynatriax", [
        ("a", "Otvori karticu Specimen Setup", "Open the Specimen Setup tab"),
        ("b", "Upiši Length, Diameter, Wet mass i Particle density",
         "Enter Length, Diameter, Wet mass and Particle density"),
    ], "setup"),
    korak("saturacija", "F", "Pokretanje saturacije", "Starting the saturation", [
        ("a", "Dodaj korak saturacije", "Add the saturation stage"),
        ("b", "Klikni Start new test", "Click Start new test"),
        ("c", "Klikni Start saturation", "Click Start saturation"),
        ("d", "Upiši inkrement CP (preporuka **50 kPa** u **90 s**)",
         "Enter the CP increment (recommended **50 kPa** over **90 s**)"),
        ("e", "Klikni Cell pressure increment", "Click Cell pressure increment"),
    ]),
    korak("cp_ventil_otvori", "F", "Otvaranje CP ventila", "Opening the CP valve", [
        ("a", "Pričekaj da CP dosegne **20 kPa**", "Wait for the CP to reach **20 kPa**"),
        ("b", "Tek tada otvori CP ventil na triaksijalnoj ćeliji", "Only then open the CP valve on the triaxial cell"),
    ]),
]
PO_KLJUCU = {k["k"]: k for k in KORACI}
STAVKE = {f'{k["k"]}.{s[0]}': (k, s) for k in KORACI for s in k["stavke"]}

# SK mješavine, vrijednosti iz _preparation/web_app.py
MATERIJALI = {
    "SK00": dict(emin=0.641, emax=0.911, kaolin=0.00, Gs=2.70),
    "SK10": dict(emin=0.47947069, emax=0.725064375, kaolin=0.10, Gs=2.69),
    "SK15": dict(emin=0.399169312, emax=0.632629838, kaolin=0.15, Gs=2.67),
    "SK20": dict(emin=0.319174427, emax=0.540548105, kaolin=0.20, Gs=2.67),
}

TXT = {
    "app": ("Dynatriax: priprema uzorka", "Dynatriax: sample preparation"),
    "naziv": ("Naziv datoteke (isti kao na Dynatriax računalu)", "File name (same as on the Dynatriax PC)"),
    "zapocni": ("Započni pripremu", "Start preparation"),
    "nastavi_n": ("Nastavi započetu pripremu", "Continue a saved preparation"),
    "nastavi": ("Nastavi", "Continue"),
    "postoji": ("Zapisnik s tim nazivom već postoji.", "A log with this name already exists."),
    "los_naziv": ("Upiši naziv bez znakova \\ / : * ? \" < > |", "Enter a name without the characters \\ / : * ? \" < > |"),
    "korak": ("Korak", "Step"), "natrag": ("Natrag", "Back"), "dalje": ("Dalje", "Next"),
    "gotovo": ("Izvršeno, dalje", "Done, next"),
    "izvrseno": ("Izvršeno u", "Done at"),
    "da": ("Da", "Yes"), "ne": ("Ne", "No"),
    "preskoci": ("Preskoči korak", "Skip step"), "razlog": ("Razlog", "Reason"),
    "preskoceno": ("Korak je preskočen", "Step skipped"),
    "idi": ("Idi na korak", "Go to step"), "novo": ("Nova priprema", "New preparation"),
    "pokreni": ("Pokreni mjerenje", "Start timer"), "prekini": ("Prekini mjerenje", "Stop timer"),
    "ponovi": ("Ponovi mjerenje", "Restart timer"),
    "preostalo": ("Preostalo", "Remaining"), "isteklo": ("vrijeme je isteklo", "time completed"),
    "prekinuto": ("prekinuto nakon", "stopped after"),
    "pijesak": ("Pjeskoviti materijal", "Sand-like material"), "glina": ("Glina", "Clay"),
    "materijal": ("Vrsta uzorka", "Sample type"), "metoda": ("Metoda pripreme", "Preparation method"),
    "suha": ("Pluvijacija kroz zrak", "Air pluviation"), "mokra": ("Pluvijacija kroz vodu", "Wet pluviation"),
    "podsabijanje": ("Podsabijanje", "Undercompaction"),
    "izradi": ("Modul za ovu metodu još nije izrađen.", "The module for this method has not been made yet."),
    "izradi_g": ("Postupak za glinu još nije izrađen.", "The procedure for clay has not been created yet."),
    "mjesavina": ("Materijal", "Material"), "D": ("Promjer (mm)", "Diameter (mm)"), "H": ("Visina (mm)", "Height (mm)"),
    "ID": ("Relativna zbijenost ID (0 - 1)", "Relative density ID (0 - 1)"), "w": ("Vlažnost (%)", "Water content (%)"),
    "n": ("Broj slojeva", "Number of layers"), "U": ("Podsabijanje prvog sloja (%)", "Undercompaction of the first layer (%)"),
    "broj": ("Upiši broj.", "Enter a number."), "raspon": ("Dopušteno", "Allowed range"),
    "mk": ("Kaolin (g)", "Kaolin (g)"), "ms": ("Pijesak (g)", "Sand (g)"), "mw": ("Voda (g)", "Water (g)"),
    "md": ("Suha masa (g)", "Dry mass (g)"), "mm": ("Vlažna masa (g)", "Wet mass (g)"),
    "msl": ("Vlažna masa po sloju (g)", "Wet mass per layer (g)"), "e0": ("Koef. pora e0", "Void ratio e0"),
    "msat": ("Zasićena masa (g)", "Saturated mass (g)"),
    "sloj": ("Sloj", "Layer"), "Un": ("Podsabijanje (%)", "Undercompaction (%)"),
    "hn": ("Visina do vrha sloja (mm)", "Height to top of layer (mm)"),
    "iz_proracuna": ("Vrijednosti iz proračuna (ciljane)", "Values from the calculation (target)"),
    "foto": ("Vlastita fotografija za ovaj korak", "Own photo for this step"),
    "msat_dx": ("Potpuno saturiran uzorak (g)", "Fully saturated sample (g)"),
    "naziv_dx": ("Naziv pokusa (isti kao naziv zapisnika)", "Test name (same as the log name)"),
    "vrijednost": ("Vrijednost", "Value"),
    "kraj": ("Priprema je završena", "Preparation completed"),
    "zapisnik": ("Zapisnik", "Log"), "preuzmi": ("Preuzmi .txt", "Download .txt"),
    "preimenuj": ("Preimenuj", "Rename"), "spremljeno": ("Spremljeno u", "Saved in"),
    "pocetak": ("Početak", "Started"), "ponisteno": ("PONIŠTENO", "UNDONE"),
    "log_pre": ("PRESKOČENO", "SKIPPED"), "log_start": ("mjerenje pokrenuto", "timer started"),
    "log_ime": ("Naziv datoteke", "File name"),
}


def jez():
    return 0 if st.session_state.get("jezik", "Hrvatski") == "Hrvatski" else 1


def t(k):
    return TXT[k][jez()]


# ---------------------------------------------------------------------------
# PRORAČUN
# ---------------------------------------------------------------------------
def mase(v):
    """Mase uzorka. D, H u mm; gustoća vode 1 g/cm3."""
    m = MATERIJALI[v["mjesavina"]]
    V = math.pi * (v["D"] / 10) ** 2 / 4 * v["H"] / 10
    e0 = m["emax"] - v["ID"] * (m["emax"] - m["emin"])
    Vs = V / (1 + e0)
    md = Vs * m["Gs"]
    mm = md * (1 + v["w"] / 100)
    return dict(e0=e0, md=md, mk=md * m["kaolin"], ms=md * (1 - m["kaolin"]), mw=mm - md,
                mm=mm, msat=md + Vs * e0, msl=mm / int(v["n"]))


def slojevi(H, n, U):
    """Podsabijanje (Ladd 1978): (sloj, Un %, visina do vrha sloja), U u %."""
    n = int(n)
    out = []
    for i in range(1, n + 1):
        Un = U - U * (i - 1) / (n - 1) if n > 1 else 0.0
        out.append((i, Un, H / n * ((i - 1) + (1 + Un / 100))))
    return out


# ---------------------------------------------------------------------------
# STANJE, ZAPISNIK, SPREMANJE
# ---------------------------------------------------------------------------
ZADANO = dict(mjesavina="SK00", D=70.0, H=140.0, ID=0.5, w=7.0, n=10, U=5.0)
GRANICE = dict(D=(10, 300), H=(10, 600), ID=(0, 1), w=(0, 100), n=(2, 50), U=(0, 50))


def sada():
    return datetime.now(ZONA).replace(tzinfo=None).isoformat(timespec="seconds")


def P():
    return st.session_state.priprema


def dogadaj(vrsta, sto="", vrijednost="", vrijeme=None):
    P()["log"].append([vrijeme or sada(), vrsta, sto, vrijednost])


def cisto(s):
    return s.replace("**", "")


def opis_stavke(i):
    if i.startswith("sloj."):
        return f'{nb(PO_KLJUCU["slojevi"])}  {t("sloj")} {i[5:]}'
    if i not in STAVKE:
        return i
    k, s = STAVKE[i]
    if k["vrsta"] == "pitanje":
        return f'{nb(k)}  {s[1 + jez()]}'
    oz = nb(k) + (f".{s[0]}" if s[0] else "")
    return f"{oz}  {cisto(s[1 + jez()])}"


def prikazi_vrijednost(v):
    return t(v) if isinstance(v, str) and v in ("pijesak", "glina", "suha", "mokra", "podsabijanje", "da", "ne") else str(v)


def tekst_zapisnika():
    p, v = P(), P()["v"]
    r = [f'{t("app")}  v{VERZIJA}', "=" * 60,
         f'{t("log_ime")}: {p["naziv"]}',
         f'{t("pocetak")}: {p["pocetak"].replace("T", " ")}']
    if v.get("materijal"):
        r.append(f'{t("materijal")}: {t(v["materijal"])}')
    if pijesak(v) and v.get("metoda"):
        r.append(f'{t("metoda")}: {t(v["metoda"])}')
    if podsabijanje(v) and (p["korak"] in ("slojevi",) or gotov(PO_KLJUCU["proracun"])) and valjano(v):
        r.append("")
        r += [f"{t(k)}: {v[k]}" for k in ("mjesavina", "D", "H", "ID", "w", "n", "U")]
        m = mase(v)
        r.append(f'Gs: {MATERIJALI[v["mjesavina"]]["Gs"]:.2f}')
        r.append(f'{t("e0")}: {m["e0"]:.3f}')
        r += [f"{t(k)}: {m[k]:.2f}" for k in ("mk", "ms", "md", "mw", "mm", "msl", "msat")]
        r += ["", f'{t("sloj")} | {t("Un")} | {t("hn")}']
        r += [f"{i:>4} | {u:6.2f} | {h:8.2f}" for i, u, h in slojevi(v["H"], v["n"], v["U"])]
    r += ["", "-" * 60]
    dan = None
    for vr, vrsta, sto, vrij in p["log"]:
        d, s = vr.split("T")
        if d != dan:
            r.append(f"{d}")
            dan = d
        if vrsta == "ok":
            x = opis_stavke(sto)
        elif vrsta == "ne":
            x = f'{t("ponisteno")}: {opis_stavke(sto)}'
        elif vrsta == "vr":
            x = f"{t(sto)} = {prikazi_vrijednost(vrij)}"
        elif vrsta in ("od", "pre") and sto not in PO_KLJUCU:
            x = f"{sto} {vrij}"
        elif vrsta == "od":
            k = PO_KLJUCU[sto]
            x = f'{nb(k)}  {k["naslov"][jez()]} {t(vrij)}'
        elif vrsta == "pre":
            k = PO_KLJUCU[sto]
            x = f'{t("log_pre")}: {nb(k)}  {k["naslov"][jez()]}' + (f" ({vrij})" if vrij else "")
        elif vrsta == "t0":
            x = f'{opis_stavke(sto)}: {t("log_start")}'
        elif vrsta == "t1":
            x = f'{opis_stavke(sto)}: {t("isteklo")}'
        elif vrsta == "tx":
            x = f'{opis_stavke(sto)}: {t("prekinuto")} {vrij}'
        else:
            x = t("kraj")
        r.append(f"[{s}] {x}")
    return "\r\n".join(r) + "\r\n"


def bajtovi():
    # BOM i CRLF: čitljivo i u Notepadu na Windowsima 7
    return tekst_zapisnika().encode("utf-8-sig")


def put_txt(naziv):
    return MAPA / f"{naziv}.txt"


def put_stanja(naziv):
    return MAPA / f".{naziv}.json"


def spremi():
    MAPA.mkdir(exist_ok=True)
    p = P()
    tmp = MAPA / ".tmp"
    tmp.write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(put_stanja(p["naziv"]))
    put_txt(p["naziv"]).write_bytes(bajtovi())


def ocisti_naziv(s):
    s = (s or "").strip()
    if s.lower().endswith(".txt"):
        s = s[:-4].strip()
    return s if s and not s.startswith(".") and not re.search(r'[\\/:*?"<>|\x00-\x1f]', s) else None


# ---------------------------------------------------------------------------
# NAPREDOVANJE KROZ KORAKE
# ---------------------------------------------------------------------------
def aktivni():
    return [k for k in KORACI if k["uvjet"](P()["v"])]


def nb(k):
    """Broj koraka: redni broj među koracima koji vrijede za odabrani materijal i metodu."""
    akt = aktivni()
    return str(akt.index(k) + 1) if k in akt else "-"


def stavka_gotova(i):
    return i in P()["ok"]


def valjano(v):
    return v.get("mjesavina") in MATERIJALI and all(
        isinstance(v.get(k), (int, float)) and a <= v[k] <= b for k, (a, b) in GRANICE.items())


def gotov(k):
    p = P()
    if k["k"] in p["pre"]:
        return True
    vr = k["vrsta"]
    if vr == "pitanje":
        o = p["v"].get("odg_" + k["k"])
        return o == "da" or (o == "ne" and all(stavka_gotova(f'{k["k"]}.{s[0]}') for s in k["stavke"]))
    if vr == "materijal":
        return bool(p["v"].get("materijal"))
    if vr == "metoda":
        return bool(p["v"].get("metoda"))
    if vr == "proracun":
        return valjano(p["v"]) and "proracun" in p["potvrda"]
    if vr == "slojevi":
        return valjano(p["v"]) and all(stavka_gotova(f"sloj.{i}") for i in range(1, int(p["v"]["n"]) + 1))
    if vr == "prazno":
        return k["k"] in p["potvrda"]
    return all(stavka_gotova(f'{k["k"]}.{s[0]}') for s in k["stavke"])


def dostupni():
    """Svi završeni koraci redom i prvi nezavršeni."""
    out = []
    for k in aktivni():
        out.append(k["k"])
        if not gotov(k):
            return out
    return out + ["kraj"]


def idi(k):
    P()["korak"] = k
    spremi()


def pomak(k, d):
    red = [x["k"] for x in aktivni()] + ["kraj"]
    novi = red[max(0, red.index(k) + d)]
    if novi == "kraj" and not P().get("kraj"):
        P()["kraj"] = True
        dogadaj("kraj")
    idi(novi)


def potvrdi_i_dalje(k):
    kor = PO_KLJUCU[k]
    if kor["vrsta"] == "jedan" and not stavka_gotova(f"{k}."):
        P()["ok"][f"{k}."] = sada()
        dogadaj("ok", f"{k}.")
    if kor["vrsta"] in ("proracun", "prazno"):
        P()["potvrda"][k] = sada()
    P()["pre"].pop(k, None)
    pomak(k, 1)


def preskoci(k):
    raz = st.session_state.get("razlog_" + k, "").strip()
    P()["pre"][k] = raz
    dogadaj("pre", k, raz)
    pomak(k, 1)


def na_kvacicu(i):
    if st.session_state["w_" + i]:
        P()["ok"][i] = sada()
        dogadaj("ok", i)
    else:
        P()["ok"].pop(i, None)
        dogadaj("ne", i)
    spremi()


def postavi(k, vr):
    if P()["v"].get(k) == vr:
        return
    P()["v"][k] = vr
    if k.startswith("odg_"):
        dogadaj("od", k[4:], vr)
    else:
        dogadaj("vr", k, vr)
    if k in ZADANO:
        # Promjena proračuna poništava potvrdu i već ugrađene slojeve
        P()["potvrda"].pop("proracun", None)
        for i in [i for i in P()["ok"] if i.startswith("sloj.")]:
            P()["ok"].pop(i)
            dogadaj("ne", i)
    spremi()


# ---------------------------------------------------------------------------
# ELEMENTI EKRANA
# ---------------------------------------------------------------------------
def kvacica(i, tekst, otkljucano):
    wk = "w_" + i
    st.session_state[wk] = stavka_gotova(i)
    st.checkbox(tekst, key=wk, on_change=na_kvacicu, args=(i,),
                disabled=not (otkljucano or stavka_gotova(i)))


def mmss(s):
    s = int(math.ceil(max(0, s)))
    return f"{s // 60:02d}:{s % 60:02d}"


def timer_start(i):
    P()["tajmer"][i] = time.time()
    P()["ok"].pop(i, None)
    dogadaj("t0", i)
    spremi()


def timer_stop(i):
    proslo = time.time() - P()["tajmer"].pop(i)
    P()["ok"][i] = sada()
    P()["prekid"][i] = mmss(proslo)
    dogadaj("tx", i, mmss(proslo))
    spremi()


@st.fragment(run_every=1)
def odbrojavanje(i, trajanje):
    t0 = P()["tajmer"].get(i)
    if t0 is None:
        return
    ost = trajanje - (time.time() - t0)
    if ost <= 0:
        kraj = datetime.fromtimestamp(t0 + trajanje, ZONA).replace(tzinfo=None).isoformat(timespec="seconds")
        P()["tajmer"].pop(i)
        P()["prekid"].pop(i, None)
        P()["ok"][i] = kraj
        dogadaj("t1", i, vrijeme=kraj)
        spremi()
        st.rerun()
    st.metric(t("preostalo"), mmss(ost))
    st.progress(min(1.0, 1 - ost / trajanje))


def tajmer(i, tekst, trajanje, otkljucano):
    with st.container(border=True):
        st.markdown(tekst)
        if i in P()["tajmer"]:
            odbrojavanje(i, trajanje)
            st.button(t("prekini"), key="tx_" + i, on_click=timer_stop, args=(i,))
        elif stavka_gotova(i):
            prek = P()["prekid"].get(i)
            st.markdown(f'{t("prekinuto")} {prek}' if prek else f'{P()["ok"][i][11:]}, {t("isteklo")}')
            st.button(t("ponovi"), key="tr_" + i, on_click=timer_start, args=(i,))
        else:
            st.button(t("pokreni"), key="t0_" + i, type="primary", disabled=not otkljucano,
                      on_click=timer_start, args=(i,))


def popis(k):
    prethodna = True
    for s in k["stavke"]:
        i = f'{k["k"]}.{s[0]}'
        if len(s) > 3:
            tajmer(i, s[1 + jez()], s[3], prethodna)
        else:
            kvacica(i, s[1 + jez()], prethodna)
        prethodna = prethodna and stavka_gotova(i)


def izbor(kljuc, opcije, naziv):
    wk = "w_" + kljuc
    st.session_state[wk] = P()["v"].get(kljuc)
    st.radio(naziv, opcije, key=wk, format_func=t, label_visibility="collapsed",
             on_change=lambda: postavi(kljuc, st.session_state[wk]))


def na_broj(k):
    s = st.session_state["w_" + k].strip().replace(",", ".")
    try:
        x = float(s)
        a, b = GRANICE[k]
        if not a <= x <= b or (k == "n" and x != int(x)):
            raise ValueError
    except ValueError:
        st.session_state["greska_" + k] = True
        return
    st.session_state["greska_" + k] = False
    postavi(k, int(x) if k == "n" else x)


def broj(k):
    # Tekstualno polje, jer brojčano polje ovisno o pregledniku prikazuje decimalni zarez
    wk, gr = "w_" + k, "greska_" + k
    if not st.session_state.get(gr):
        v = P()["v"][k]
        st.session_state[wk] = str(v) if k == "n" else f"{v:g}"
    elif wk not in st.session_state:
        st.session_state[gr] = False
        st.session_state[wk] = f'{P()["v"][k]:g}'
    st.text_input(t(k), key=wk, on_change=na_broj, args=(k,))
    if st.session_state.get(gr):
        a, b = GRANICE[k]
        st.error(f'{t("broj")} {t("raspon")}: {a} - {b}')


def proracun():
    v = P()["v"]
    st.session_state["w_mjesavina"] = v["mjesavina"]
    a, b = st.columns(2)
    with a:
        st.selectbox(t("mjesavina"), list(MATERIJALI), key="w_mjesavina",
                     on_change=lambda: postavi("mjesavina", st.session_state["w_mjesavina"]))
        broj("D")
        broj("H")
        broj("ID")
    with b:
        broj("w")
        broj("n")
        broj("U")
    if any(st.session_state.get("greska_" + k) for k in GRANICE):
        return False
    m = mase(v)
    for red in (("ms", "mk", "mw"), ("md", "mm", "msl")):
        for c, k in zip(st.columns(3), red):
            c.metric(t(k), f"{m[k]:.2f}")
    st.caption(f'Gs: {MATERIJALI[v["mjesavina"]]["Gs"]:.2f}   |   {t("e0")}: {m["e0"]:.3f}   |   {t("msat")}: {m["msat"]:.2f}')
    st.table(pd.DataFrame([(str(i), f"{u:.2f}", f"{h:.2f}") for i, u, h in slojevi(v["H"], v["n"], v["U"])],
                          columns=[t("sloj"), t("Un"), t("hn")]).set_index(t("sloj")))
    return True


def vrijednosti_setup():
    """Vrijednosti iz proračuna, s nazivima kao u Dynatriax softveru."""
    v = P()["v"]
    if not (podsabijanje(v) and valjano(v)):
        return
    st.caption(t("iz_proracuna"))
    st.table(pd.DataFrame([
        ("Length (mm)", f'{v["H"]:.2f}'),
        ("Diameter (mm)", f'{v["D"]:.2f}'),
        ("Wet mass (g)", f'{mase(v)["mm"]:.2f}'),
        ("Particle density (Mg/m3)", f'{MATERIJALI[v["mjesavina"]]["Gs"]:.2f}'),
        (t("msat_dx"), f'{mase(v)["msat"]:.2f}'),
    ], columns=["Dynatriax", t("vrijednost")]).set_index("Dynatriax"))


def ekran_slojevi():
    v = P()["v"]
    st.metric(t("msl"), f'{mase(v)["msl"]:.2f}')
    preth = True
    for i, _, h in slojevi(v["H"], v["n"], v["U"]):
        kvacica(f"sloj.{i}", f'{t("sloj")} {i}:  h = **{h:.2f} mm**', preth)
        preth = preth and stavka_gotova(f"sloj.{i}")


# ---------------------------------------------------------------------------
# EKRANI
# ---------------------------------------------------------------------------
def nova(naziv):
    st.session_state.priprema = dict(naziv=naziv, pocetak=sada(), korak="racunalo", ok={}, pre={}, potvrda={},
                                     tajmer={}, prekid={}, v=dict(ZADANO), log=[], kraj=False)
    spremi()


def ekran_pocetak():
    st.title(t("app"))
    with st.form("novo"):
        unos = st.text_input(t("naziv"), key="novi_naziv", placeholder="047_cyc_undr_sk10_ID50_csr015_eff200")
        if st.form_submit_button(t("zapocni"), type="primary"):
            n = ocisti_naziv(unos)
            if not n:
                st.error(t("los_naziv"))
            elif put_txt(n).exists() or put_stanja(n).exists():
                st.error(t("postoji"))
            else:
                nova(n)
                st.rerun()
    if MAPA.exists():
        stare = sorted(MAPA.glob(".*.json"), key=lambda f: -f.stat().st_mtime)
        if stare:
            st.subheader(t("nastavi_n"))
            f = st.selectbox(t("nastavi_n"), stare, format_func=lambda f: f.name[1:-5], label_visibility="collapsed")
            if st.button(t("nastavi")):
                st.session_state.priprema = json.loads(f.read_text(encoding="utf-8"))
                st.rerun()


def ekran_kraj():
    st.title(t("kraj"))
    p = P()
    with st.form("ime"):
        unos = st.text_input(t("naziv"), value=p["naziv"])
        if st.form_submit_button(t("preimenuj")):
            n, staro = ocisti_naziv(unos), p["naziv"]
            if not n:
                st.error(t("los_naziv"))
            elif n != staro:
                if n.lower() != staro.lower() and (put_txt(n).exists() or put_stanja(n).exists()):
                    st.error(t("postoji"))
                else:
                    for fn in (put_txt, put_stanja):
                        if fn(staro).exists():
                            fn(staro).rename(fn(n))
                    p["naziv"] = n
                    dogadaj("vr", "log_ime", n)
                    spremi()
                    st.rerun()
    st.download_button(t("preuzmi"), bajtovi(), file_name=f'{p["naziv"]}.txt', mime="text/plain", type="primary")
    st.caption(f'{t("spremljeno")}: {put_txt(p["naziv"])}')
    st.code(tekst_zapisnika().replace("\r\n", "\n"), language=None)
    st.button(t("natrag"), on_click=idi, args=(aktivni()[-1]["k"],))


def ekran_korak(k):
    """Lijevo korak, desno slike (ako ih ima)."""
    if k["vrsta"] == "slojevi" and valjano(P()["v"]):
        lijevo, desno = st.columns([3, 2], gap="large")
        v = P()["v"]
        with desno:
            ug = 0
            while stavka_gotova(f"sloj.{ug + 1}"):
                ug += 1
            st.image(slike.slojevi_svg(slojevi(v["H"], v["n"], v["U"]), v["H"], ug, jez()), width="stretch")
    elif slike.ima(k["k"]):
        lijevo, desno = st.columns([3, 2], gap="large")
        with desno:
            slike.prikazi(k["k"], jez())
    else:
        lijevo, _ = st.columns([3, 2], gap="large")
    with lijevo:
        sadrzaj_koraka(k)
        st.caption(f'{t("foto")}: slike/{k["k"]}.jpg')


def sadrzaj_koraka(k):
    p, kk = P(), k["k"]
    st.caption(FAZE[k["faza"]][jez()])
    st.markdown(f'#### {t("korak")} {nb(k)} / {len(aktivni())}')
    st.title(k["naslov"][jez()])
    moze = True
    vr = k["vrsta"]
    if vr == "popis":
        popis(k)
    elif vr == "naziv":
        st.caption(t("naziv_dx"))
        st.code(p["naziv"], language=None)
        popis(k)
    elif vr == "setup":
        vrijednosti_setup()
        popis(k)
    elif vr == "jedan" and stavka_gotova(f"{kk}."):
        st.caption(f'{t("izvrseno")} {p["ok"][f"{kk}."][11:]}')
    elif vr == "pitanje":
        izbor("odg_" + kk, ["da", "ne"], k["naslov"][jez()])
        if p["v"].get("odg_" + kk) == "ne":
            popis(k)
    elif vr == "materijal":
        izbor("materijal", ["pijesak", "glina"], t("materijal"))
    elif vr == "metoda":
        izbor("metoda", ["podsabijanje", "suha", "mokra"], t("metoda"))
    elif vr == "u_izradi":
        st.subheader(t(p["v"]["metoda"]))
        st.info(t("izradi"))
        popis(k)
    elif vr == "prazno":
        st.info(t("izradi_g"))
    elif vr == "proracun":
        moze = proracun()
    elif vr == "slojevi":
        ekran_slojevi()
    if kk in p["pre"] and p["pre"][kk] is not None:
        st.warning(t("preskoceno") + (f': {p["pre"][kk]}' if p["pre"][kk] else ""))

    st.divider()
    if vr not in ("jedan", "proracun", "prazno"):
        moze = gotov(k)
    a, b = st.columns([1, 2])
    a.button(t("natrag"), on_click=pomak, args=(kk, -1), disabled=aktivni()[0] is k, width="stretch")
    novo = vr == "jedan" and not stavka_gotova(f"{kk}.")
    b.button(t("gotovo") if novo else t("dalje"), on_click=potvrdi_i_dalje if kk not in p["pre"] or novo else pomak,
             args=(kk,) if kk not in p["pre"] or novo else (kk, 1), type="primary", disabled=not moze, width="stretch")
    if vr not in ("materijal", "metoda") and not gotov(k):
        with st.popover(t("preskoci")):
            st.text_input(t("razlog"), key="razlog_" + kk)
            st.button(t("preskoci"), key="pre_" + kk, on_click=preskoci, args=(kk,))


def naziv_koraka(x):
    if x == "kraj":
        return t("zapisnik")
    return f'{nb(PO_KLJUCU[x])}  {PO_KLJUCU[x]["naslov"][jez()]}'


def bocna():
    with st.sidebar:
        st.radio("Jezik / Language", ["Hrvatski", "English"], key="jezik", horizontal=True)
        if "priprema" not in st.session_state:
            return
        p = P()
        st.markdown(f'**{p["naziv"].replace("_", chr(92) + "_")}**')
        akt = aktivni()
        st.progress(sum(gotov(k) for k in akt) / len(akt))
        tren = PO_KLJUCU.get(p["korak"], {}).get("faza")
        for f, ime in FAZE.items():
            kf = [k for k in akt if k["faza"] == f]
            if not kf:
                continue
            red = f"{ime[jez()]}  {sum(gotov(k) for k in kf)}/{len(kf)}"
            st.markdown(f"**{red}**" if f == tren else red)
        dost = dostupni()
        if p["korak"] not in dost:
            dost.append(p["korak"])
        st.session_state["skok"] = p["korak"]
        oznake = {x: naziv_koraka(x) for x in dost}
        st.selectbox(t("idi"), dost, key="skok", format_func=oznake.get,
                     on_change=lambda: idi(st.session_state["skok"]))
        with st.expander(t("zapisnik")):
            st.code(tekst_zapisnika().replace("\r\n", "\n"), language=None, height=300)
            st.download_button(t("preuzmi"), bajtovi(), file_name=f'{p["naziv"]}.txt', mime="text/plain", key="dl_b")
        if st.button(t("novo")):
            spremi()
            del st.session_state["priprema"]
            st.rerun()


def main():
    st.set_page_config(page_title="Dynatriax", layout="wide")
    st.markdown("""<style>
      [data-testid="stMainBlockContainer"] {max-width:1250px; padding-top:3.5rem}
      [data-testid="stCheckbox"] p, [data-testid="stMain"] [data-testid="stRadio"] p {font-size:1.15rem}
      [data-testid="stCheckbox"] {padding:.25rem 0}
      [data-testid="stMain"] h1 {font-size:2rem; line-height:1.25}
      [data-testid="stMain"] .stButton button {min-height:3rem}
    </style>""", unsafe_allow_html=True)
    if "priprema" in st.session_state and P()["korak"] not in PO_KLJUCU and P()["korak"] != "kraj":
        P()["korak"] = dostupni()[-1]
    bocna()
    if "priprema" not in st.session_state:
        ekran_pocetak()
        return
    k = P()["korak"]
    if k != "kraj" and k not in [x["k"] for x in aktivni()]:
        k = P()["korak"] = dostupni()[-1]
    if k == "kraj":
        ekran_kraj()
    else:
        ekran_korak(PO_KLJUCU[k])


if __name__ == "__main__":
    main()
