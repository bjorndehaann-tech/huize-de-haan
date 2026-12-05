// =====================================================================
//  Thuisteam – instellingen
//  Zolang "firebase" op null staat, draait de app in DEMO-modus
//  (alles wordt alleen op dit apparaat bewaard, meldingen zijn nagebootst).
//
//  Stap 3 van de handleiding: plak hieronder jouw firebaseConfig.
// =====================================================================

window.APP_CONFIG = {
  firebase: {
    apiKey: "AIzaSyAS9QZkP5R0pxQZhJDLa7VNLBxnANtoaH4",
    authDomain: "huize-de-haan.firebaseapp.com",
    projectId: "huize-de-haan",
    storageBucket: "huize-de-haan.firebasestorage.app",
    messagingSenderId: "734839823247",
    appId: "1:734839823247:web:59121e92cb961fbb27c9fa"
  },
  /* Voorbeeld (vervang door jouw eigen gegevens uit de Firebase-console):
  firebase: {
    apiKey: "AIza...",
    authDomain: "thuisteam-12345.firebaseapp.com",
    projectId: "thuisteam-12345",
    storageBucket: "thuisteam-12345.appspot.com",
    messagingSenderId: "1234567890",
    appId: "1:1234567890:web:abcdef123456"
  },
  */

  // Het adres waar de app online staat (voor het tikken op een melding).
  // Leeg laten mag: dan wordt het huidige adres gebruikt.
  appUrl: "https://bjorndehaann-tech.github.io/huize-de-haan/"
};
