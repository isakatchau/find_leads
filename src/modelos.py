"""Modelos, constantes e utilitários compartilhados."""
from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, Field


# Centro do Ipiranga (lat, lng) e raio de busca em metros.
IPIRANGA_CENTER: tuple[float, float] = (-23.5874, -46.6097)
RAIO_METROS: int = 2000


# Categorias do ICP: cada chave é o nome normalizado da categoria.
# foursquare_categories: IDs de categoria do Foursquare que mapeiam para essa categoria.
# ticket_brl: ticket médio estimado do serviço de site para esse segmento.
# prioridade: 1 (alta) → 3 (baixa).
# canal_padrao: canal de abordagem padrão para essa categoria.
CATEGORIAS_ICP: dict[str, dict] = {
    "marmoraria":          {"foursquare_categories": ["5454144b498ec1f095bff2f2"], "ticket_brl": 2500, "prioridade": 1, "canal_padrao": "whatsapp"},      # Construction Supplies Store
    "odonto_estetica":     {"foursquare_categories": ["4bf58dd8d48988d178941735"], "ticket_brl": 2000, "prioridade": 1, "canal_padrao": "whatsapp"},      # Dentist
    "estetica_beleza":     {"foursquare_categories": ["4bf58dd8d48988d110951735", "4f04aa0c2fb6e1c99f3db0b8", "4bf58dd8d48988d1ed941735"], "ticket_brl": 1500, "prioridade": 2, "canal_padrao": "instagram_dm"},  # Hair Salon, Nail Salon, Spa
    "oficina_mecanica":    {"foursquare_categories": ["52f2ab2ebcbc57f1066b8b44"], "ticket_brl": 1500, "prioridade": 2, "canal_padrao": "whatsapp"},      # Automotive Repair Shop
    "contabilidade":       {"foursquare_categories": ["4bf58dd8d48988d124941735"], "ticket_brl": 2000, "prioridade": 2, "canal_padrao": "email"},         # Office (genérico — sinal fraco)
    "clinica_veterinaria": {"foursquare_categories": ["4d954af4a243a5684765b473"], "ticket_brl": 1500, "prioridade": 2, "canal_padrao": "instagram_dm"},  # Veterinarian
    "pet_shop":            {"foursquare_categories": ["4bf58dd8d48988d100951735", "5032897c91d4c4b30a586d69"], "ticket_brl": 1200, "prioridade": 3, "canal_padrao": "instagram_dm"},  # Pet Supplies Store, Pet Service
    "academia":            {"foursquare_categories": ["4bf58dd8d48988d176941735", "4bf58dd8d48988d175941735"], "ticket_brl": 1500, "prioridade": 3, "canal_padrao": "instagram_dm"},  # Gym, Gym and Studio
    "escola_curso":        {"foursquare_categories": ["52e81612bcbc57f1066b7a48", "4f04b10d2fb6e1c99f3db0be"], "ticket_brl": 2500, "prioridade": 2, "canal_padrao": "email"},  # Language School, Music School
}


class Lead(BaseModel):
    place_id: str
    nome: str
    categoria_google: str
    categoria: str
    telefone: str = ""
    website: str = ""
    endereco: str = ""
    latitude: float | None = None
    longitude: float | None = None
    rating: float | None = None
    total_reviews: int = 0
    status_site: Literal["sem_site", "site_existente"]
    score: int = Field(ge=0, le=100)


class Diagnostico(BaseModel):
    problema_principal: str = Field(max_length=200)
    angulo_venda: str = Field(max_length=250)
    tom_recomendado: str
    canal_recomendado: Literal["whatsapp", "email", "instagram_dm"]
    mensagem_personalizada: str | None = None
    confianca: Literal["alta", "media", "baixa"]
    feedback_revisor: str | None = None


def categoria_de_foursquare_category(category_id: str) -> str | None:
    """Mapeia um category_id do Foursquare para a categoria normalizada do ICP."""
    for categoria, info in CATEGORIAS_ICP.items():
        if category_id in info["foursquare_categories"]:
            return categoria
    return None


def calcular_score(
    rating: float | None,
    total_reviews: int,
    status_site: str,
    prioridade_categoria: int,
) -> int:
    """Score 0-100. Alto = boa reputação + sem site + categoria de ticket alto."""
    score = 0
    if rating:
        score += min(30, int(rating * 6))
    if total_reviews:
        score += min(20, int(math.log(max(total_reviews, 1)) * 4))
    score += 30 if status_site == "sem_site" else 10
    score += 25 - (prioridade_categoria * 5)
    return min(100, max(0, score))
