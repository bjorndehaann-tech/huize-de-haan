"""Vaste gegevens van Huize de Haan."""

from datetime import timedelta

DOMAIN = "huize_de_haan"
CONF_REFRESH_TOKEN = "refresh_token"

# Publieke web-instellingen, dezelfde als in config.js van de app.
# De toegang wordt geregeld door het inloggen en de regels in Firestore.
API_KEY = "AIzaSyAS9QZkP5R0pxQZhJDLa7VNLBxnANtoaH4"
PROJECT_ID = "huize-de-haan"

# Alleen open klusjes en boodschappen worden gelezen, elke 2 minuten.
# Zo blijft het ruim binnen de gratis limiet van Firestore.
SCAN_INTERVAL = timedelta(minutes=2)
