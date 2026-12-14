<img src="custom_components/pl_darts/brand/icon.png" width="96" align="right" alt="">

# 🎯 PDC Darts voor Home Assistant

Zie in Home Assistant **wanneer, waar, hoe laat en wie** er speelt in de **PDC Premier League Darts** en op het **WK darten** in Alexandra Palace, met uitslagen en de ranglijst.

## Wat je krijgt

### Premier League (apparaat "Premier League Darts")

| Entiteit | Wat het laat zien |
|---|---|
| `calendar.pl_darts_calendar` | Elke speelavond (stad + zaal) én elke partij als afspraak |
| `sensor.pl_darts_next_night` | Begintijd van de volgende avond, met stad, zaal en de indeling |
| `sensor.pl_darts_next_match` | Begintijd van de volgende partij, met beide spelers |
| `sensor.pl_darts_live_match` | Partij die nu bezig is, met tussenstand (anders `Geen`) |
| `sensor.pl_darts_last_result` | Laatst gespeelde partij met uitslag |
| `sensor.pl_darts_standings` | Koploper; de hele ranglijst staat in het attribuut `stand` |

### WK darten (apparaat "WK Darts")

| Entiteit | Wat het laat zien |
|---|---|
| `calendar.pl_darts_wk_calendar` | Elke sessie (middag/avond) met de partijen, en elke partij apart |
| `sensor.pl_darts_wk_status` | Bijv. *Begint 11 december*, *Bezig: Ronde 3* of *Wereldkampioen: …*; met wie er nog in zit |
| `sensor.pl_darts_wk_next_session` | Begintijd van de volgende sessie, met rondes en partijen |
| `sensor.pl_darts_wk_next_match` | Begintijd van de volgende WK-partij |
| `sensor.pl_darts_wk_last_result` | Laatst gespeelde WK-partij met uitslag (in sets) |

Het WK-schema komt van Wikipedia. De begintijd van elke sessie is exact; voor de partijen daarna in dezelfde sessie wordt de tijd geschat. Staat het artikel van een nieuwe editie nog als concept (Draft) op Wikipedia, dan wordt dat concept gebruikt.

Tussen seizoenen (zoals nu) staan de 17 speelavonden van het nieuwe seizoen al in de agenda, samen met alle avonden en uitslagen van vorig seizoen. De stand toont dan de eindstand van vorig jaar.

## Installeren via HACS

1. HACS → rechtsboven ⋮ → **Custom repositories**
2. URL van deze repository, categorie **Integration** → Add
3. Zoek **PDC Darts** → Download → herstart Home Assistant
4. **Instellingen → Apparaten & diensten → Integratie toevoegen → PDC Darts**

Er hoeft niets ingesteld te worden. Het eigen icoon verschijnt vanaf Home Assistant 2026.3.

## Dashboard

Plak [`examples/dashboard-kaart.yaml`](examples/dashboard-kaart.yaml) in een handmatige kaart. Alleen standaardkaarten, niets extra nodig. Een voorbeeld-melding vóór elke speelavond staat in [`examples/automatisering-melding.yaml`](examples/automatisering-melding.yaml).

## Hoe het werkt (en wat je moet weten)

- **Wedstrijden, tijden en uitslagen** komen bij voorkeur van de onofficiële API van SofaScore: die heeft exacte begintijden en live tussenstanden. SofaScore blokkeert echter vaak verzoeken die niet uit een browser komen. Dan schakelt de integratie automatisch over op **Wikipedia** (de seizoenspagina, CC BY-SA). Daar staan de indeling en uitslagen per avond; de begintijd per partij wordt dan geschat, en live tussenstanden zijn er niet. Na een blokkade wordt SofaScore pas na 6 uur opnieuw geprobeerd. In de attributen `bron` en `bron_fout` zie je welke bron er gebruikt wordt.
- **Steden en zalen** staan in `const.py` (`SCHEDULES`), overgenomen van het officiële PDC-schema. Voor een nieuw seizoen voeg je daar één blok toe.
- **De stand** wordt zelf berekend uit de uitslagen: winnaar 5 punten, verliezend finalist 3, verliezende halvefinalisten 2. Bij gelijke stand telt eerst het aantal gewonnen avonden, dan gewonnen partijen. Play-off-wedstrijden tellen niet mee.
- **Begintijd** van een avond zonder bekende indeling is een schatting (19:00 Britse tijd = 20:00 bij ons). Zodra de partijen bekend zijn, gebruikt de agenda de echte tijden.

## Ontwikkelen

```bash
pytest tests
```

De tests draaien zonder Home Assistant; ze controleren het inlezen van wedstrijden, de puntentelling en het koppelen aan het schema.

---

*Niet verbonden aan de PDC of SofaScore.*
