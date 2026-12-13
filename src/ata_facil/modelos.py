"""Modelos da ata: estruturas simples, serializáveis e auditáveis."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class ItemAcao:
    descricao: str
    responsavel: str = ""
    prazo_texto: str = ""
    prazo_iso: str = ""  # AAAA-MM-DD quando o prazo é resolvível
    linha: int = 0  # linha da transcrição de onde saiu (auditoria)


@dataclass
class ItemExtraido:
    texto: str
    linha: int = 0


@dataclass
class Ata:
    titulo: str = "Ata de reunião"
    data_iso: str = ""
    participantes: list[str] = field(default_factory=list)
    pauta: list[ItemExtraido] = field(default_factory=list)
    decisoes: list[ItemExtraido] = field(default_factory=list)
    acoes: list[ItemAcao] = field(default_factory=list)
    pendencias: list[ItemExtraido] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)

    def para_dict(self) -> dict:
        return asdict(self)
