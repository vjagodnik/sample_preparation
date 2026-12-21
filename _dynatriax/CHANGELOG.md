# Dnevnik verzija: Dynatriax, priprema uzorka

Verzija se postavlja u `dynatriax.py` (`VERZIJA`) i upisuje se u zaglavlje svakog zapisnika.

Format: `glavna.manja.zakrpa`
- **zakrpa** (0.1.**X**): popravak sitnice ili dopuna koraka
- **manja** (0.**X**.0): nova funkcija ili veća izmjena postupka
- **glavna** (**X**.0.0): 1.0.0 kada program postane služben i javan

---

## 0.5.0 (2026-12-21)
- Koraci se numeriraju redom (1, 2, 3 ...) prema odabranom materijalu i metodi; podkoraci a, b, c ...
- Na ekranu koraka piše "Korak N / ukupno"
- Fotografije se imenuju po ključu koraka koji piše na dnu svakog koraka, npr. `slike/aktuator.jpg`
- Pokretanje saturacije: dodan klik na Start saturation prije inkrementa CP

## 0.4.0 (2026-12-21)
- Korak 11: pitanje o promjeru donjeg i gornjeg postolja
- Korak 13: spajanje linije s BP solenoidom; Bypass prije položaja ventila na panelu
- Koraci 24 do 24d: klip u najviši položaj i blokada, gornji dio ćelije, spuštanje klipa na uzorak, nuliranje load cella, otpuštanje blokade
- Korak 25: postavljanje ćelije na okvir (bivši korak 25 uključen u 24b)
- Korak 26-27: prvo punjenje vodom iz vodovoda
- Korak 29-1: fiksiranje baze, spuštanje aktuatora i spajanje s klipom vijkom
- Korak 29a: CP na 15 kPa, otvaranje CP ventila, CP na 20 kPa
- Korak 30d: naziv pokusa i New test; Specimen Setup je sada 30dx, uz masu potpuno saturiranog uzorka
- Korak 30e: dodavanje saturacije, Start new test i inkrement CP (50 kPa u 90 s); bivši korak 31 uklonjen

## 0.3.1 (2026-12-17)
- Streamlit zaključan na 1.66.1: novije verzije ne rade u preglednicima za Windows 7

## 0.3.0 (2026-12-15)
- Slike uz korake, desno od popisa radnji (`slike.py`)
- Sheme: položaji ventila 0-1-1 i 1-0-1, smjer perkolacije CO2 i vode, slojevi podsabijanja
- Isječci iz hardverskog priručnika, ako postoji `prirucnik/hardware.pdf` (nije u repozitoriju)
- Vlastite fotografije: `slike/<broj koraka>.jpg` ili `.png`, npr. `13.jpg`, `13_2.jpg`
- Nova ovisnost: `pymupdf`

## 0.2.1 (2026-12-15)
- Korak 31a: CP ventil se otvara tek kada CP dosegne 20 kPa

## 0.2.0 (2026-12-15)
- Koraci 5a i 7a: vraćanje CP i BP voda nakon nuliranja
- Korak 23b-i: podešavanje drenažne cijevi od gornje kape do ćelije
- Korak 24a: nuliranje load cella prije spajanja klipa
- Korak 26-27: odzračni ventil pri punjenju ćelije
- Korak 29a: otvaranje CP ventila i podizanje CP na 20 kPa (pijesak)
- Koraci 30c, 30d i 30e: spuštanje CP na 0 kPa, Specimen Setup i Start new test

## 0.1.0 (2026-12-15)
- Prva verzija: koraci 1 do 31, svaki na svom ekranu, na hrvatskom i engleskom
- Mjerači vremena: 1 min za CDC, 15 min za CO2
- Proračun podsabijanja i masa za SK00, SK10, SK15 i SK20
- Zapisnik u `logs/<naziv>.txt`, nastavak započete pripreme, preskakanje koraka uz razlog
- Još nije izrađeno: postupak za glinu (30a), pluvijacija kroz zrak i kroz vodu
