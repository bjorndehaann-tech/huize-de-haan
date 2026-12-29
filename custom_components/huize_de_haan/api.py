"""Praat met Firebase: inloggen en de lijsten in Firestore."""

from __future__ import annotations

import time
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout

from .const import API_KEY, PROJECT_ID

LOGIN_URL = "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword"
TOKEN_URL = "https://securetoken.googleapis.com/v1/token"
DOCS_URL = (
    f"https://firestore.googleapis.com/v1/projects/{PROJECT_ID}"
    "/databases/(default)/documents"
)
TIMEOUT = ClientTimeout(total=20)


class HaanError(Exception):
    """Firebase is niet bereikbaar of geeft een fout."""


class HaanAuthError(HaanError):
    """Inloggen lukt niet (meer) of het account heeft geen toegang."""


def encode(value: Any) -> dict[str, Any]:
    """Zet een gewone waarde om naar de Firestore-notatie."""
    if value is None:
        return {"nullValue": None}
    if isinstance(value, bool):
        return {"booleanValue": value}
    if isinstance(value, int):
        return {"integerValue": str(value)}
    if isinstance(value, list):
        return {"arrayValue": {"values": [encode(v) for v in value]}}
    return {"stringValue": str(value)}


def decode(value: dict[str, Any]) -> Any:
    """Zet een Firestore-waarde om naar een gewone waarde."""
    kind, raw = next(iter(value.items()))
    if kind == "integerValue":
        return int(raw)
    if kind == "arrayValue":
        return [decode(v) for v in raw.get("values", [])]
    if kind == "mapValue":
        return {k: decode(v) for k, v in raw.get("fields", {}).items()}
    return raw


class HaanApi:
    """Kleine Firestore-client voor Huize de Haan."""

    def __init__(self, session: ClientSession, refresh_token: str | None = None) -> None:
        """Start met een bewaarde sleutel, of zonder als er nog ingelogd wordt."""
        self._session = session
        self.refresh_token = refresh_token
        self.uid: str | None = None
        self._id_token: str | None = None
        self._expires = 0.0

    async def _call(self, method: str, url: str, **kwargs: Any) -> tuple[int, Any]:
        try:
            async with self._session.request(
                method, url, timeout=TIMEOUT, **kwargs
            ) as resp:
                return resp.status, await resp.json(content_type=None)
        except (ClientError, TimeoutError, ValueError) as err:
            raise HaanError(f"Firebase is niet bereikbaar: {type(err).__name__}") from err

    async def login(self, email: str, password: str) -> None:
        """Log een keer in. Het wachtwoord wordt niet bewaard."""
        status, data = await self._call(
            "POST",
            LOGIN_URL,
            params={"key": API_KEY},
            json={"email": email, "password": password, "returnSecureToken": True},
        )
        if status == 400:
            raise HaanAuthError("E-mailadres of wachtwoord klopt niet")
        if status != 200:
            raise HaanError(f"Inloggen gaf fout {status}")
        self.refresh_token = data["refreshToken"]
        self.uid = data["localId"]
        self._id_token = data["idToken"]
        self._expires = time.monotonic() + int(data["expiresIn"]) - 300

    async def _token(self) -> str:
        if self._id_token is None or time.monotonic() >= self._expires:
            status, data = await self._call(
                "POST",
                TOKEN_URL,
                params={"key": API_KEY},
                data={"grant_type": "refresh_token", "refresh_token": self.refresh_token},
            )
            if status in (400, 401, 403):
                raise HaanAuthError("De aanmelding is verlopen")
            if status != 200:
                raise HaanError(f"Vernieuwen gaf fout {status}")
            self.uid = data["user_id"]
            self._id_token = data["id_token"]
            self._expires = time.monotonic() + int(data["expires_in"]) - 300
        return self._id_token

    async def _docs(self, method: str, path: str, **kwargs: Any) -> Any:
        headers = {"Authorization": f"Bearer {await self._token()}"}
        status, data = await self._call(method, DOCS_URL + path, headers=headers, **kwargs)
        if status == 401:
            self._id_token = None
            raise HaanError("De toegang moet vernieuwd worden")
        if status == 403:
            raise HaanAuthError("Dit account heeft geen toegang tot de lijst")
        if status != 200:
            raise HaanError(f"Firestore gaf fout {status}")
        return data

    async def _query(self, query: dict[str, Any]) -> list[dict[str, Any]]:
        rows = await self._docs("POST", ":runQuery", json={"structuredQuery": query})
        return [
            {
                **{k: decode(v) for k, v in row["document"].get("fields", {}).items()},
                "id": row["document"]["name"].rsplit("/", 1)[1],
            }
            for row in rows
            if "document" in row
        ]

    async def open_tasks(self) -> list[dict[str, Any]]:
        """Klusjes die nog niet gedaan zijn, nieuwste eerst."""
        tasks = await self._query(
            {
                "from": [{"collectionId": "tasks"}],
                "where": {
                    "fieldFilter": {
                        "field": {"fieldPath": "status"},
                        "op": "IN",
                        "value": encode(["open", "claimed"]),
                    }
                },
                "limit": 100,
            }
        )
        return sorted(tasks, key=lambda t: t.get("createdAt") or 0, reverse=True)

    async def done_tasks(self) -> list[dict[str, Any]]:
        """Klusjes die gedaan zijn."""
        return await self._query(
            {
                "from": [{"collectionId": "tasks"}],
                "where": {
                    "fieldFilter": {
                        "field": {"fieldPath": "status"},
                        "op": "EQUAL",
                        "value": encode("done"),
                    }
                },
                "limit": 5000,
            }
        )

    async def groceries(self) -> list[dict[str, Any]]:
        """Boodschappen, oudste eerst."""
        return await self._query(
            {
                "from": [{"collectionId": "groceries"}],
                "orderBy": [{"field": {"fieldPath": "createdAt"}}],
                "limit": 200,
            }
        )

    async def members(self) -> dict[str, str]:
        """Namen van de gezinsleden."""
        rows = await self._query({"from": [{"collectionId": "members"}], "limit": 10})
        return {row["id"]: row.get("name") or "" for row in rows}

    async def als_lid(self, actie: Any, fields: dict[str, Any], veld: str) -> None:
        """Schrijf op naam van een gezinslid, of op eigen naam als dat niet mag."""
        try:
            await actie(fields)
        except HaanAuthError:
            if fields[veld] == self.uid:
                raise
            await actie(fields | {veld: self.uid})

    async def add(self, collection: str, fields: dict[str, Any]) -> None:
        """Voeg een document toe."""
        await self._docs(
            "POST",
            f"/{collection}",
            json={"fields": {k: encode(v) for k, v in fields.items()}},
        )

    async def patch(self, collection: str, doc: str, fields: dict[str, Any]) -> None:
        """Pas alleen de genoemde velden aan van een bestaand document."""
        params = [("updateMask.fieldPaths", k) for k in fields]
        params.append(("currentDocument.exists", "true"))
        await self._docs(
            "PATCH",
            f"/{collection}/{doc}",
            params=params,
            json={"fields": {k: encode(v) for k, v in fields.items()}},
        )

    async def delete(self, collection: str, doc: str) -> None:
        """Verwijder een document."""
        await self._docs("DELETE", f"/{collection}/{doc}")
