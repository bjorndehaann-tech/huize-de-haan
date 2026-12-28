# Huize de Haan

Klusjes, boodschappen en complimentjes voor thuis.

- De app staat op https://bjorndehaann-tech.github.io/huize-de-haan/
- `custom_components/huize_de_haan` is de koppeling voor Home Assistant. Die maakt twee lijsten: **Klusjes** en **Boodschappen**. Afvinken en toevoegen werkt beide kanten op. De lijsten worden elke 2 minuten ververst.
- In het menu komt **Ons huis**: het dashboard met lampen, energie, huishouden en recepten. De eigen plaatjes, recepten en apparaatnamen staan niet in deze map. Die voeg je toe als zipbestand via het tandwiel bij de integratie.

## In Home Assistant zetten

1. Ga naar **Instellingen > Marketplace** en kies rechtsboven **Toevoegen via link**.
2. Vul `bjorndehaann-tech/huize-de-haan` in en installeer.
3. Voeg bij **Apparaten & diensten** de integratie **Huize de Haan** toe en log in met je account van de app. Het wachtwoord wordt niet bewaard.

## Dashboard op een Nest-scherm

Instellingen, Apparaten en diensten, Huize de Haan, tandwiel, **Dashboard op een Nest-scherm**. Daarna zet de schakelaar `Keukenscherm` het dashboard aan (dashboard) of uit (fotolijst). Het scherm gebruikt [DashCast](https://github.com/stestagg/dashcast), een eigen gebruiker zonder beheerrechten en een toegangssleutel die een half uur geldig is.

## Muziek

Met Music Assistant speelt het dashboard afspeellijsten, albums en radio op een speler naar keuze. Zet daarvoor `"muziek": {"speler": "media_player.…", "naam": "Soundbar"}` in `instellingen.json`.

## Tablet

Op een Android-tablet vult het dashboard het hele scherm en komt de radio uit de tablet zelf. Na vijf minuten verschijnen foto's uit het Immich-album met 'keuken' in de naam, of anders de favorieten. Daarvoor is de integratie Immich nodig. Met `"rust": 10` in `instellingen.json` wordt het tien minuten, met `0` gaat het uit.

## Foto's op de tv

Dezelfde foto's als op de tablet, als schermbeveiliging op een Android-tv of Chromecast met Google TV. Kies achter het tandwiel **Foto's op de tv** en vul het adres in bij de app ImmichFrame. De hele foto blijft in beeld, staande foto's komen per twee en de rand is wazig in plaats van zwart. Wie het adres heeft, kan alleen de foto's in dit album zien.

## Seintjes over stroom

Een melding als stroom morgen uitzonderlijk goedkoop of duur is, en als er een kwartier lang veel zonnestroom naar het net gaat. Op alle telefoons, en op de tablet zolang het geldt. Hoogstens één keer per dag per soort en nooit 's nachts. De grenzen staan achter het tandwiel bij **Seintjes over stroom**, met een knop voor een proefbericht.

## Nieuwe lampen

Een nieuwe Hue-lamp komt vanzelf op het dashboard, met de naam uit Home Assistant. Wil je een lamp daar niet, verberg hem dan in Home Assistant.
