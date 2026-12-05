# Huize de Haan (Thuisteam) – handleiding

Een eigen app voor jullie twee: wie iets ziet liggen zet het op de lijst, de ander krijgt een melding,
en na het afvinken kun je elkaar een complimentje sturen. Alles is gratis.

**Wat je gebruikt**

| Onderdeel | Waarvoor | Kosten |
|---|---|---|
| **Firebase** (Google) | Inloggen + de gedeelde lijst die live bijwerkt | Gratis (Spark-abonnement, geen creditcard nodig) |
| **ntfy** (app op iPhone) | Pushmeldingen | Gratis |
| **GitHub Pages** (of Netlify) | De app online zetten | Gratis |

Reken op ongeveer 30–45 minuten voor de eerste keer. Je hoeft niets te programmeren: alleen klikken, kopiëren en plakken.

> **Eerst even proberen?** Open `index.html` via een webserver of zet de map meteen online (stap 5).
> Zolang `config.js` niet is ingevuld draait de app in **demo-modus**: alles blijft op dat ene apparaat
> en met *Wissel* speel je beide personen.

---

## Stap 1 – Firebase-project aanmaken

1. Ga naar **console.firebase.google.com** en log in met een Google-account.
2. Klik **Project maken** → naam bijv. `thuisteam` → Google Analytics mag **uit** → **Project maken**.
3. Klik op de projectpagina op het **web-icoontje `</>`** (“App toevoegen”).
   Bijnaam: `thuisteam`. Firebase Hosting **niet** aanvinken. Klik **App registreren**.
4. Je ziet nu een blok code met `const firebaseConfig = { ... }`. **Kopieer alleen het deel tussen de accolades**
   (apiKey, authDomain, projectId, …). Die heb je bij stap 4 nodig.

## Stap 2 – Inloggen aanzetten en jullie accounts maken

1. Linkermenu: **Build → Authentication → Aan de slag**.
2. Tabblad **Sign-in method** → **E-mail/wachtwoord** → eerste schakelaar **aan** → Opslaan.
3. Tabblad **Users** → **Gebruiker toevoegen** → jouw e-mail + een wachtwoord.
4. Nog een keer voor je vrouw (zij kan haar eigen wachtwoord kiezen; vul het samen in).

## Stap 3 – De database aanmaken en beveiligen

1. Linkermenu: **Build → Firestore Database → Database maken**.
2. Locatie: kies **eur3 (europe-west)** of een andere Europese locatie. Kies **productiemodus**.
3. Ga naar het tabblad **Regels (Rules)**. Wis alles en plak de inhoud van het bestand `firestore.rules`.
4. Vervang `jij@voorbeeld.nl` en `partner@voorbeeld.nl` door jullie twee e-mailadressen
   (precies zoals bij stap 2, in kleine letters). Klik **Publiceren**.

Nu kan alleen iemand die met één van die twee adressen inlogt de lijst zien of aanpassen.

## Stap 4 – config.js invullen

Open `config.js` in een teksteditor (Kladblok, TextEdit in platte-tekst-modus of VS Code) en vervang

```js
firebase: null,
```

door jouw gegevens uit stap 1, zo:

```js
firebase: {
  apiKey: "AIza...",
  authDomain: "thuisteam-12345.firebaseapp.com",
  projectId: "thuisteam-12345",
  storageBucket: "thuisteam-12345.appspot.com",
  messagingSenderId: "1234567890",
  appId: "1:1234567890:web:abcdef123456"
},
```

Let op de komma na de laatste accolade. De `apiKey` is niet geheim: de beveiliging zit in de regels van stap 3.

## Stap 5 – De app online zetten

**Optie A – GitHub Pages (blijft altijd staan)**

1. Maak een gratis account op **github.com**.
2. Rechtsboven **+ → New repository** → naam `thuisteam` → **Public** → **Create repository**.
3. Klik **uploading an existing file** en sleep **alle bestanden** uit deze map erin
   (`index.html`, `config.js`, `sw.js`, `manifest.webmanifest`, de iconen). Klik **Commit changes**.
4. **Settings → Pages** → bij *Branch* kies `main` en `/ (root)` → **Save**.
5. Na een minuut staat de app op `https://JOUWNAAM.github.io/thuisteam/`.

**Optie B – Netlify Drop (snelst)**
Ga naar **app.netlify.com/drop**, maak een gratis account en sleep de hele map erin. Je krijgt meteen een adres.

Wil je dat een tik op een melding de app opent? Zet het adres dan in `config.js` bij `appUrl` en upload `config.js` opnieuw.

## Stap 6 – Op jullie iPhones zetten (allebei doen)

1. Open het adres in **Safari** (niet Chrome).
2. Tik op **Deel** (vierkantje met pijl) → **Zet op beginscherm** → **Voeg toe**.
3. Open **Thuisteam** vanaf het beginscherm en log in.
4. Vul je voornaam in. Je ziet een **ntfy-onderwerp** (bijv. `thuisteam-ape3kurdx…`) – tik op 📋 om het te kopiëren – en tik **Opslaan**.

## Stap 7 – Meldingen aanzetten met ntfy (allebei doen)

1. Installeer de gratis app **ntfy** uit de App Store.
2. Open ntfy → **+** → plak je onderwerp uit stap 6 → **Subscribe**. Server laten staan op `ntfy.sh`.
3. Sta meldingen toe als iOS erom vraagt.
4. Terug in Thuisteam: tik op je rondje rechtsboven → **Stuur mezelf een testmelding**. Binnen een paar seconden komt hij binnen.

Ieder heeft een **eigen** onderwerp. Houd het geheim: wie de naam kent kan je meldingen sturen.
Zet in ntfy-berichten niets privés – ze lopen via de publieke ntfy.sh-server.

---

## Zo werkt het

| Wat je doet | Wat de ander krijgt |
|---|---|
| **+** → klusje op de lijst zetten (“voor wie tijd heeft”, “voor jou” of “mezelf”) | 🧺 *Nieuw klusje: …* |
| **💪 Ik pak ’m** | 💪 *… pakt het op* — en jij kiest wanneer je een herinnering wilt (tot 3 dagen vooruit) |
| **✅ Klaar** | ✅ *… heeft het gedaan – geef een complimentje* |
| **🌟 Compliment geven** (tabblad Gedaan) | 🌟 *Compliment van …* |
| **💛 Duwtje** | 💛 *Zin om dit vandaag op te pakken? 😊* — of je eigen tekst |

Tip om samen af te spreken: wie iets ziet zet het erop (in plaats van te vragen), de ander pakt het binnen een dag op
of zegt “toch niet”, en een afgevinkt klusje krijgt altijd een complimentje. 💛

## Problemen?

- **“Dit account heeft geen toegang”** → het e-mailadres staat niet (precies zo) in de regels van stap 3.
- **“E-mail of wachtwoord klopt niet”** → controleer de gebruiker bij Authentication → Users; je kunt daar het wachtwoord resetten.
- **Geen melding** → klopt het onderwerp in ntfy exact met dat in Thuisteam? Staan meldingen voor ntfy aan in iOS-Instellingen? Heeft de ander zijn/haar onderwerp al opgeslagen?
- **Wijziging zie je niet** → sluit de app helemaal af (omhoog vegen) en open hem opnieuw.
- **Demo-modus blijft staan** → `config.js` is nog niet (goed) ingevuld of nog niet opnieuw geüpload.
