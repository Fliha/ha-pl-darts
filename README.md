<img src="custom_components/pl_darts/brand/icon.png" width="96" align="right" alt="">

# 🎯 PDC Darts voor Home Assistant

Volg de **PDC Premier League Darts** en het **WK darten** (Alexandra Palace) in Home Assistant: wie speelt wanneer, waar en hoe laat, uitslagen met 3-darts-gemiddelden, de ranglijst, en een melding als jouw favoriete spelers spelen.

*[English below](#-english)*

[![Openen in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Fliha&repository=ha-pl-darts&category=integration)

## Wat je krijgt

### Premier League (apparaat "Premier League Darts")

| Entiteit | Wat het laat zien |
|---|---|
| `calendar.pl_darts_calendar` | Elke speelavond (stad + zaal) én elke partij als afspraak, met uitslag en gemiddelden |
| `sensor.pl_darts_next_night` | Begintijd van de volgende avond, met stad, zaal en de indeling |
| `sensor.pl_darts_next_match` | Begintijd van de volgende partij |
| `sensor.pl_darts_live_match` | Partij die nu bezig is (anders `Geen`) |
| `sensor.pl_darts_last_result` | Laatste uitslag; alle partijen van die avond staan in het attribuut `uitslagen` |
| `sensor.pl_darts_standings` | Koploper; de hele ranglijst staat in het attribuut `stand` |

### WK darten (apparaat "WK Darts")

| Entiteit | Wat het laat zien |
|---|---|
| `calendar.pl_darts_wk_calendar` | Elke sessie (middag/avond) met de partijen, en elke partij apart |
| `sensor.pl_darts_wk_status` | Bijv. *Begint 11 december*, *Bezig: Ronde 3* of *Wereldkampioen: …*, met wie er nog in zit |
| `sensor.pl_darts_wk_next_session` | Volgende (of lopende) sessie, met rondes en partijen |
| `sensor.pl_darts_wk_next_match` | Begintijd van de volgende WK-partij |
| `sensor.pl_darts_wk_live_match` | WK-partij die nu waarschijnlijk bezig is |
| `sensor.pl_darts_wk_last_result` | Laatste uitslag; de uitslagen van de laatste twee sessies staan in `uitslagen` |

### Meldingen (voor allebei)

`event.pl_darts_uitslag` gaat af bij **elke nieuwe uitslag** (`uitslag`) en als een **partij begint** (`partij_begint`). In de attributen staan spelers, stand, winnaar, ronde, competitie en gemiddelden.

De makkelijkste manier om daar iets mee te doen is de blueprint **"PDC Darts – melding voor favoriete spelers"**: kies je spelers (bijv. *Van Gerwen*, *Littler*) en je telefoon, klaar.

[![Blueprint importeren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FFliha%2Fha-pl-darts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffliha%2Fpdc_darts_melding.yaml)

### Spoilervrij (voor allebei)

Kijk je een partij later terug? Zet **`switch.pl_darts_spoilervrij`** aan. Dan verbergt de integratie overal de uitslagen: in de sensoren (`stand`, `winnaar` en gemiddelden worden leeg, `uitslag_verborgen: true`), in de agenda, in de stand van de Premier League en bij de wereldkampioen. Er gaan dan ook geen uitslag-meldingen uit; "partij begint" wel. Wie tegen wie speelt blijft gewoon zichtbaar. Zet hem uit en alles is weer te zien.

### WK-schema-kaart

De integratie levert zelf een dashboardkaart mee die het hele WK als schema laat zien, per ronde, met uitslagen en de partijen van vandaag in een rode rand. Je hoeft niets extra te installeren: voeg een kaart toe en kies **"PDC Darts – WK-schema"**, of handmatig:

```yaml
type: custom:pl-darts-schema-card
```

Tabbladen "Deel 1–4" tonen elk een kwart van het schema (ronde 1 t/m 4), "Finales" de kwartfinales tot en met de finale. Staat **Spoilervrij** aan, dan zie je geen uitslagen en ook niet wie er doorging (alleen ronde 1 en de partijen van vandaag). Het idee komt van [lbogardi/darts-bracket-card](https://github.com/lbogardi/darts-bracket-card).

## Installeren

1. Klik op **Openen in HACS** hierboven (of HACS → ⋮ → **Custom repositories** → deze URL, categorie **Integration**)
2. **Download** → herstart Home Assistant
3. [**Integratie toevoegen → PDC Darts**](https://my.home-assistant.io/redirect/config_flow_start/?domain=pl_darts). Er hoeft niets ingesteld te worden.

## Dashboard

Plak [`examples/dashboard-kaart.yaml`](examples/dashboard-kaart.yaml) in een handmatige kaart. Alleen standaardkaarten, niets extra nodig. Je krijgt de volgende avond/sessie, de laatste uitslagen (winnaar vet, met gemiddelden), de stand en de agenda.

## Hoe het werkt (en wat je moet weten)

- **Bronnen.** Premier League: bij voorkeur de onofficiële SofaScore-API (exacte tijden, live stand); die blokkeert vaak servers, en dan wordt automatisch **Wikipedia** gebruikt (CC BY-SA). Het WK komt altijd van Wikipedia. In de attributen `bron` en `bron_fout` zie je wat er gebruikt wordt.
- **Tijden.** De begintijd van een avond/sessie is exact; voor latere partijen wordt de tijd geschat. Welke partij "bezig" is, wordt via Wikipedia afgeleid: de eerste partij zonder uitslag in een begonnen sessie.
- **Vertraging.** Wikipedia wordt door vrijwilligers bijgewerkt; uitslagen verschijnen meestal binnen enkele minuten na een partij. Tijdens het WK wordt elke 5 minuten gekeken.
- **Stand Premier League** wordt zelf berekend: winnaar 5, verliezend finalist 3, verliezende halvefinalisten 2 punten; bij gelijke stand gewonnen avonden, dan gewonnen partijen.
- **Nieuw seizoen.** Steden en zalen staan in `const.py` (`SCHEDULES`); WK-data in `wk.py` (`WK_DATES`).
- **Na een herstart** worden oude uitslagen niet opnieuw gemeld.

---

## 🇬🇧 English

Follow the **PDC Premier League Darts** and the **PDC World Darts Championship** in Home Assistant: who plays when and where, results with three-dart averages, the league table, and notifications for your favourite players. The entities and their attributes use Dutch names (e.g. `uitslagen` = results, `stand` = table, `winnaar` = winner, `gemiddelde_1/2` = averages); the UI is translated to English.

**Install:** add this repository to HACS as a custom repository (category *Integration*), download, restart, then add the **PDC Darts** integration. No configuration needed.

**Notifications:** `event.pl_darts_uitslag` fires with event type `uitslag` (result) or `partij_begint` (match starts). Import the blueprint above and pick your favourite players.

**Spoiler-free:** turn on `switch.pl_darts_spoilervrij` to hide all results, winners, averages, the league table and the champion (sensors, calendar and result notifications). Pairings stay visible.

**Bracket card:** the integration ships its own card, no extra install: `type: custom:pl-darts-schema-card` (WK only, respects spoiler-free).

**Data sources:** SofaScore's unofficial API when reachable, otherwise Wikipedia (CC BY-SA). Times after the first match of a session are estimates; results appear when Wikipedia is updated, usually within minutes.

---

## Ontwikkelen

```bash
pytest tests
```

De tests draaien zonder Home Assistant.

Gemaakt door Fliha, met hulp van Claude (AI). / *Made by Fliha, with help from Claude (AI).*

De WK-schema-kaart en de spoilervrij-stand zijn geïnspireerd op [darts-bracket-card](https://github.com/lbogardi/darts-bracket-card) van [lbogardi](https://github.com/lbogardi). / *The bracket card and spoiler-free mode were inspired by lbogardi's darts-bracket-card.*

*Niet verbonden aan de PDC, SofaScore of Wikipedia. / Not affiliated with the PDC, SofaScore or Wikipedia.*
