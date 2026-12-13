"""Ata Fácil — ata de reunião 100% local, sem nuvem.

Cole a transcrição; a extração determinística separa decisões, itens de
ação com responsável e prazo, participantes, pauta e pendências para
revisão humana antes de exportar. Nenhum módulo deste pacote importa
rede: nada sai da máquina.
"""

from .extracao import extrair_ata
from .modelos import Ata, ItemAcao, ItemExtraido
from .render import ata_para_html, ata_para_markdown

__version__ = "1.0.0"
__all__ = [
    "Ata",
    "ItemAcao",
    "ItemExtraido",
    "ata_para_html",
    "ata_para_markdown",
    "extrair_ata",
]
