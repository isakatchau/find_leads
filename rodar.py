"""CLI: orquestra scraper + diagnóstico Claude + escrita do CSV."""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table

from src.csv_writer import escrever_csv
from src.modelos import Diagnostico, Lead
from src.scraper import buscar_leads


console = Console()


def _checar_env(so_scraper: bool) -> dict[str, str]:
    """Valida env vars obrigatórias. Sai com erro se faltar."""
    obrigatorias = ["FOURSQUARE_API_KEY"]
    if not so_scraper:
        obrigatorias.append("CLAUDE_CODE_OAUTH_TOKEN")

    valores: dict[str, str] = {}
    faltando: list[str] = []
    for var in obrigatorias:
        val = os.environ.get(var, "").strip()
        if not val:
            faltando.append(var)
        else:
            valores[var] = val

    if faltando:
        console.print(
            "[bold red]Erro:[/bold red] variáveis de ambiente faltando no .env: "
            + ", ".join(faltando)
        )
        console.print("Veja [cyan].env.example[/cyan] e preencha um arquivo [cyan].env[/cyan].")
        sys.exit(1)

    return valores


def _imprimir_resumo(
    total_scrapeado: int,
    leads_finais: list[Lead],
    tempo_segundos: float,
) -> None:
    """Imprime resumo da rodada: contagens, tempo e top 5 por score."""
    console.print()
    console.print(f"[bold]Total scrapeado:[/bold] {total_scrapeado}")
    console.print(f"[bold]Total no CSV:[/bold] {len(leads_finais)}")
    console.print(f"[bold]Tempo total:[/bold] {tempo_segundos:.1f}s")

    if not leads_finais:
        return

    tabela = Table(title="Top 5 leads por score")
    tabela.add_column("Nome")
    tabela.add_column("Categoria")
    tabela.add_column("Rating", justify="right")
    tabela.add_column("Reviews", justify="right")
    tabela.add_column("Score", justify="right")
    for lead in leads_finais[:5]:
        tabela.add_row(
            lead.nome,
            lead.categoria,
            f"{lead.rating:.1f}" if lead.rating is not None else "-",
            str(lead.total_reviews),
            str(lead.score),
        )
    console.print(tabela)


def main() -> None:
    parser = argparse.ArgumentParser(description="Scraper de SMBs do Ipiranga.")
    parser.add_argument("--max-leads", type=int, default=20)
    parser.add_argument(
        "--so-scraper",
        action="store_true",
        help="Pula diagnóstico IA, gera CSV só com dados do scraper.",
    )
    parser.add_argument("--output-dir", type=str, default="data")
    args = parser.parse_args()

    load_dotenv()
    env = _checar_env(so_scraper=args.so_scraper)

    output_dir = Path(args.output_dir)
    inicio = time.time()

    console.rule("[bold cyan]Etapa 1: scraper Google Places")
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TimeElapsedColumn(),
        console=console,
        transient=True,
    ) as progresso:
        progresso.add_task("Buscando leads no Foursquare", total=None)
        leads = buscar_leads(env["FOURSQUARE_API_KEY"], progress=progresso)

    total_scrapeado = len(leads)
    console.print(f"Leads coletados: [bold]{total_scrapeado}[/bold]")

    leads.sort(key=lambda l: l.score, reverse=True)
    leads_finais = leads[: args.max_leads]

    leads_com_diag: list[tuple[Lead, Diagnostico | None]]
    if args.so_scraper:
        console.print("[yellow]--so-scraper ativo: pulando diagnóstico IA.[/yellow]")
        leads_com_diag = [(lead, None) for lead in leads_finais]
    else:
        # Import preguiçoso pra não exigir o SDK em --so-scraper.
        from src.diagnostico import diagnosticar

        console.rule("[bold cyan]Etapa 2: diagnóstico Claude")
        leads_com_diag = []
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("{task.completed}/{task.total}"),
            TimeElapsedColumn(),
            console=console,
        ) as progresso:
            task = progresso.add_task("Diagnosticando", total=len(leads_finais))
            for lead in leads_finais:
                progresso.update(task, description=f"Diagnosticando {lead.nome[:30]}")
                try:
                    diag = asyncio.run(diagnosticar(lead))
                except Exception as exc:  # noqa: BLE001
                    console.print(
                        f"[red]Erro diagnosticando {lead.nome}:[/red] {exc}"
                    )
                    diag = None
                leads_com_diag.append((lead, diag))
                progresso.advance(task)

    console.rule("[bold cyan]Etapa 3: escrever CSV")
    arquivo = escrever_csv(leads_com_diag, output_dir)
    console.print(f"CSV salvo em: [bold green]{arquivo}[/bold green]")

    _imprimir_resumo(total_scrapeado, leads_finais, time.time() - inicio)


if __name__ == "__main__":
    main()
