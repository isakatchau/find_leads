"""Escrita do CSV final com leads + diagnóstico."""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from src.modelos import Diagnostico, Lead


COLUNAS = [
    "place_id",
    "nome",
    "categoria",
    "telefone",
    "website",
    "endereco",
    "rating",
    "total_reviews",
    "status_site",
    "score",
    "problema_principal",
    "angulo_venda",
    "tom_recomendado",
    "canal_recomendado",
    "mensagem_sugerida",
    "confianca_diagnostico",
    "observacoes",
]


def escrever_csv(
    leads_com_diagnostico: list[tuple[Lead, Diagnostico | None]],
    output_dir: Path,
) -> Path:
    """Escreve o CSV final em output_dir e devolve o Path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d_%H%M")
    arquivo = output_dir / f"ipiranga_leads_{ts}.csv"

    with arquivo.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUNAS)
        writer.writeheader()
        for lead, diag in leads_com_diagnostico:
            row = {
                "place_id": lead.place_id,
                "nome": lead.nome,
                "categoria": lead.categoria,
                "telefone": lead.telefone,
                "website": lead.website,
                "endereco": lead.endereco,
                "rating": lead.rating if lead.rating is not None else "",
                "total_reviews": lead.total_reviews,
                "status_site": lead.status_site,
                "score": lead.score,
            }
            if diag is None:
                row.update(
                    {
                        "problema_principal": "",
                        "angulo_venda": "",
                        "tom_recomendado": "",
                        "canal_recomendado": "",
                        "mensagem_sugerida": "",
                        "confianca_diagnostico": "",
                        "observacoes": "erro no diagnóstico",
                    }
                )
            else:
                row.update(
                    {
                        "problema_principal": diag.problema_principal,
                        "angulo_venda": diag.angulo_venda,
                        "tom_recomendado": diag.tom_recomendado,
                        "canal_recomendado": diag.canal_recomendado,
                        "mensagem_sugerida": diag.mensagem_personalizada or "",
                        "confianca_diagnostico": diag.confianca,
                        "observacoes": diag.feedback_revisor or "",
                    }
                )
            writer.writerow(row)

    return arquivo
