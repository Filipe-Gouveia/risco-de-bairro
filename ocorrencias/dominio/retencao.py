"""Prazos de retenção e eliminação de dados (RNF007)."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from core.dominio.datas import subtrair_meses


@dataclass(frozen=True)
class PoliticaDeRetencao:
    meses_detalhes_ocorrencia: int = 3
    anos_resumo_ocorrencia: int = 5
    meses_auditoria: int = 6
    dias_notificacoes: int = 7

    def limite_detalhes(self, agora: datetime) -> datetime:
        """Ocorrências registradas antes deste momento perdem descrição, evidências, análise e histórico."""
        return subtrair_meses(agora, self.meses_detalhes_ocorrencia)

    def limite_resumo(self, agora: datetime) -> datetime:
        """Registros resumidos e análises de denúncia anteriores a este momento são anonimizados."""
        return subtrair_meses(agora, self.anos_resumo_ocorrencia * 12)

    def limite_auditoria(self, agora: datetime) -> datetime:
        return subtrair_meses(agora, self.meses_auditoria)

    def limite_notificacoes(self, agora: datetime) -> datetime:
        return agora - timedelta(days=self.dias_notificacoes)
