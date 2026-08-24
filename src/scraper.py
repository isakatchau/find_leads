"""Coleta de SMBs no Ipiranga via Foursquare Places API."""
from __future__ import annotations

import ssl
import time

import httpx
import truststore

from src.modelos import (
    CATEGORIAS_ICP,
    IPIRANGA_CENTER,
    RAIO_METROS,
    Lead,
    calcular_score,
    categoria_de_foursquare_category,
)

FSQ_BASE = "https://places-api.foursquare.com/places/search"
FSQ_API_VERSION = "2025-06-17"


def buscar_leads(api_key: str, progress=None) -> list[Lead]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "X-Places-Api-Version": FSQ_API_VERSION,
        "Accept": "application/json",
    }
    lat, lng = IPIRANGA_CENTER
    vistos: set[str] = set()
    leads: list[Lead] = []

    ssl_ctx = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    with httpx.Client(timeout=30.0, verify=ssl_ctx) as client:
        for categoria, info in CATEGORIAS_ICP.items():
            for cat_id in info["foursquare_categories"]:
                # rating/stats/hours são fields Premium (cobram crédito);
                # ficamos só nos Pro grátis. Score perde granularidade de reputação.
                params = {
                    "ll": f"{lat},{lng}",
                    "radius": RAIO_METROS,
                    "fsq_category_ids": cat_id,
                    "limit": 50,
                    "fields": "fsq_place_id,name,location,categories,tel,website,email,social_media",
                }
                try:
                    resp = client.get(FSQ_BASE, headers=headers, params=params)
                    if resp.status_code == 429:
                        time.sleep(2)
                        resp = client.get(FSQ_BASE, headers=headers, params=params)
                    resp.raise_for_status()
                    data = resp.json()
                except Exception as e:
                    if progress:
                        progress.console.print(f"[yellow]erro {cat_id}: {e}[/yellow]")
                    continue

                for place in data.get("results", []):
                    pid = place.get("fsq_place_id")
                    if not pid or pid in vistos:
                        continue
                    vistos.add(pid)

                    # rating/total_reviews ficaram None/0 — fields Premium não pedidos.
                    rating = None
                    total_reviews = 0

                    website = place.get("website") or ""
                    status_site = "sem_site" if not website else "site_existente"

                    score = calcular_score(
                        rating, total_reviews, status_site, info["prioridade"]
                    )

                    location = place.get("location", {})
                    endereco = location.get("formatted_address", "")

                    leads.append(Lead(
                        place_id=pid,
                        nome=place.get("name", ""),
                        categoria_google=cat_id,
                        categoria=categoria,
                        telefone=place.get("tel", "") or "",
                        website=website,
                        endereco=endereco,
                        latitude=place.get("latitude"),
                        longitude=place.get("longitude"),
                        rating=rating,
                        total_reviews=total_reviews,
                        status_site=status_site,
                        score=score,
                    ))

                    if progress:
                        progress.advance(progress.task_ids[0])

                time.sleep(2.0)  # rate limit instantâneo do Sandbox tier é apertado

    return leads
