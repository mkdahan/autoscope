from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from ..config import HTTP_TIMEOUT, RDW_BASE, USER_AGENT
from ..models import DatasetHit

# Public, official or well-documented government endpoints.
# Most EU states do not publish a free plate API; we still return research links.
EU_DEEPLINKS = {
    "NL": "https://ovi.rdw.nl/",
    "GB": "https://www.gov.uk/check-mot-history",
    "DE": "https://www.kba.de/",
    "FR": "https://siv.interieur.gouv.fr/",
    "IT": "https://www.ilportaledellautomobilista.it/",
    "ES": "https://sede.dgt.gob.es/",
    "PL": "https://info-car.pl/",
    "SE": "https://www.transportstyrelsen.se/",
    "NO": "https://www.vegvesen.no/",
    "FI": "https://www.traficom.fi/",
    "BE": "https://www.mobilit.fgov.be/",
    "AT": "https://www.bmimi.gv.at/",
    "IE": "https://www.motorscan.ie/",
    "PT": "https://www.imt-ip.pt/",
    "CZ": "https://www.mdcr.cz/",
}


async def lookup_europe(
    client: httpx.AsyncClient,
    plate: str,
    eu_country: str | None,
) -> dict[str, Any]:
    datasets: list[DatasetHit] = []
    vehicle = None
    country = (eu_country or "NL").upper()

    if country == "NL":
        kenteken = plate.replace("-", "").upper()
        url = f"{RDW_BASE}/m9d7-ebf2.json?kenteken={quote(kenteken)}"
        try:
            r = await client.get(
                url,
                headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
                timeout=HTTP_TIMEOUT,
            )
            r.raise_for_status()
            rows = r.json()
            if isinstance(rows, list) and rows:
                vehicle = rows[0]
            datasets.append(
                DatasetHit(
                    dataset="rdw_nl",
                    label="RDW הולנד — רישום רכב פתוח",
                    records=rows if isinstance(rows, list) else [],
                )
            )
        except Exception as exc:  # noqa: BLE001
            datasets.append(
                DatasetHit(
                    dataset="rdw_nl",
                    label="RDW הולנד — רישום רכב פתוח",
                    records=[],
                    error=str(exc),
                )
            )

        for extra_id, label in (
            ("vezc-m2t6", "דלק / פליטות RDW"),
            ("8ys7-d773", "קריאות תיקון RDW"),
        ):
            extra_url = f"{RDW_BASE}/{extra_id}.json?kenteken={quote(kenteken)}"
            try:
                r = await client.get(
                    extra_url,
                    headers={"User-Agent": USER_AGENT},
                    timeout=HTTP_TIMEOUT,
                )
                r.raise_for_status()
                rows = r.json() if r.content else []
                datasets.append(
                    DatasetHit(dataset=f"rdw_{extra_id}", label=label, records=rows if isinstance(rows, list) else [])
                )
            except Exception as exc:  # noqa: BLE001
                datasets.append(
                    DatasetHit(
                        dataset=f"rdw_{extra_id}",
                        label=label,
                        records=[],
                        error=str(exc),
                    )
                )

    datasets.append(
        DatasetHit(
            dataset="eu_portal",
            label=f"פורטל ממשלתי ({country})",
            records=[{"portal": EU_DEEPLINKS.get(country, ""), "country": country, "plate": plate}],
        )
    )
    return {"vehicle": vehicle, "datasets": datasets, "eu_country": country}
