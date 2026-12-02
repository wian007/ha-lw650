<img src="custom_components/lw650/brand/icon@2x.png" alt="" width="112" align="right">

# LW650 Labelprinter voor Home Assistant

[![Openen in de Marketplace van uw Home Assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=wian007&repository=ha-lw650&category=integration)
[![Printer toevoegen in uw Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=lw650)

De eerste knop opent deze repository in de Marketplace (voorheen HACS) van uw
eigen Home Assistant. De tweede knop start daarna het toevoegen van de printer.

Print labels op de **123inkt LW650** via Bluetooth vanuit Home Assistant: met
een knop, een automatisering, of met spraak via Assist en Google Assistant.

Bijvoorbeeld vrieslabels: "Ingevroren" en de datum van vandaag, twee per label
met een knipstreep in het midden (rol 28 × 89 mm).

```
Ingevroren  ┆  Ingevroren
29-11-2026  ┆  29-11-2026
```

## Wat het doet

- Actie **`lw650.print_label`** met de velden `text`, `show_date`, `date`
  (leeg = vandaag), `extra`, `half` (twee per label) en `quantity` (aantal
  stickers). Met `half: true` en `quantity: 6` komen er 3 labels uit.
- Het label wordt in Home Assistant getekend en als TSPL via Bluetooth
  verstuurd (SIZE / GAP / BITMAP / PRINT), getest op een echte LW650.
- Home Assistant maakt per printopdracht verbinding en verbreekt die daarna.
  De Labelife-app op de telefoon kan de printer dus gewoon blijven gebruiken
  (alleen niet tegelijk).

## Installeren

1. **Bluetooth-bereik:** Home Assistant moet de printer kunnen bereiken, met
   zijn eigen Bluetooth of met een ESPHome Bluetooth-proxy met
   `active: true` bij de printer. Zie `examples/esphome_proxy.yaml`.
2. **Integratie:** met de eerste knop hierboven, of via Instellingen ›
   Marketplace (voorheen HACS) als eigen repository, of kopieer
   `custom_components/lw650` naar `/config/custom_components/`. Herstart Home
   Assistant.
3. **Toevoegen:** Instellingen › Apparaten en diensten › Integratie toevoegen
   › *LW650 Labelprinter*. Home Assistant vindt de printer zelf (service
   FEE7), of u vult het Bluetooth-adres in (staat in de Labelife-app of `bluetoothctl devices`).
4. **Testen:** Ontwikkelaarstools › Acties › `lw650.print_label`.

```yaml
action: lw650.print_label
data:
  text: Ingevroren
  quantity: 6
  half: true
```

## Op het dashboard

De printer krijgt in Home Assistant een apparaat met invoervelden:

| Veld | Wat het doet |
|---|---|
| **Labeltekst** | Bovenste regel, bijvoorbeeld *Ingevroren* |
| **Extra regel** | Optioneel, bijvoorbeeld *4 porties* |
| **Stickers** | Hoeveel stickers u nodig hebt |
| **Twee per label** | Zelfde tekst twee keer met knipstreep (6 stickers = 3 labels) |
| **Datum op label** | Datum van vandaag erop |
| **Printen** | Print met de waarden hierboven |
| **Vrieslabels** | Snelknop: *Ingevroren* + datum, twee per label; alleen het aantal komt uit **Stickers** |

De velden onthouden hun waarde, ook na een herstart. Zet ze op het dashboard
via Instellingen › Apparaten en diensten › LW650 › het apparaat ›
*Toevoegen aan dashboard*, of met een kaart zoals deze (met de entiteiten
zoals Home Assistant ze in het Nederlands aanmaakt):

```yaml
type: entities
title: Labelprinter
entities:
  - text.lw650_labeltekst
  - text.lw650_extra_regel
  - number.lw650_stickers
  - switch.lw650_twee_per_label
  - switch.lw650_datum_op_label
  - type: button
    entity: button.lw650_printen
    name: Printen
    action_name: Print
```

## Spraak

- **Assist** (Nederlands): `examples/assist_nl.yaml`. Zeg "print 6 labels
  ingevroren" of "print 4 vrieslabels soep".
- **Google Assistant**: geef de knop **Vrieslabels** vrij voor Google
  (Instellingen › Spraakassistenten › Google Assistant › Entiteiten).
  Google ziet een knop als scène: "Hé Google, activeer Vrieslabels". Met een
  routine in de Google Home-app maakt u er "Hé Google, vrieslabels" van.
  Google geeft geen vrije tekst door; voor andere labels: Assist, of scripts
  zoals in `examples/google_scripts.yaml`.

## Meer dan één printer

Met twee of meer printers in deze integratie weet de actie
`lw650.print_label` (en dus Assist, scripts en Google) niet vanzelf welke
printer bedoeld is. Zet daarom bij één printer via **Configureren** de optie
**Standaardprinter voor de printactie** aan. Kiest u later een andere, dan gaat
het vinkje bij de vorige vanzelf uit. Met `config_entry_id` in de actie kiest u
altijd zelf een printer. De knoppen op het dashboard horen al bij hun eigen
printer.

## Instellingen

Via **Configureren** op de integratie: labelmaat, tussenruimte, zwarting,
printrichting, kleuren omdraaien, Bluetooth-pakketgrootte en pauze per pakket.
Mislukt een print via een proxy halverwege, verlaag dan de pakketgrootte
(bijvoorbeeld naar 100) of verhoog de pauze (bijvoorbeeld naar 30 ms).

## Problemen

- *"is not in Bluetooth range"*: Home Assistant ziet de printer niet. Zet de
  printer aan, sluit de Labelife-app, of zet een proxy dichterbij.
- *"Could not connect"*: de printer is nog met de telefoon verbonden, of de
  proxy heeft geen vrije verbinding.
- Debuglog: `logger: logs: custom_components.lw650: debug`.

## Ontwikkelen

```bash
uv run --no-project --python 3.13 --with pytest-homeassistant-custom-component \
  --with bleak-retry-connector --with pillow --with aiousbwatcher --with pyserial \
  --with habluetooth --with bluetooth-adapters --with bluetooth-auto-recovery \
  --with dbus-fast pytest -q
```

Lettertype: DejaVu Sans Bold (vrije licentie, zie `fonts/LICENSE`).
