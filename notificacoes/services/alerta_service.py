from django.db import transaction
from django.db.models import Count, Q

from notificacoes.dominio.mensagem import MensagemDeAlerta
from notificacoes.exceptions import AlertaInvalido
from notificacoes.models import Alerta, Notificacao, TipoNotificacao
from notificacoes.services.destinatarios import criterio_para
from ocorrencias.exceptions import OcorrenciaNaoEncontrada
from ocorrencias.models import Ocorrencia


class AlertaService:
    """Emissão de alertas de risco pela Central (RF009)."""

    @staticmethod
    def ocorrencias_que_podem_gerar_alerta(limite: int = 50):
        """Ocorrências já classificadas (RF009 ³), ainda com os detalhes disponíveis."""
        return list(
            Ocorrencia.objects.filter(analise__isnull=False, dados_eliminados_em__isnull=True)
            .select_related("analise")
            .order_by("-registrada_em")[:limite]
        )

    @staticmethod
    def _obter(codigo) -> Ocorrencia:
        ocorrencia = Ocorrencia.objects.filter(codigo=codigo).select_related("analise", "morador").first()
        if ocorrencia is None:
            raise OcorrenciaNaoEncontrada()
        if not hasattr(ocorrencia, "analise"):
            raise AlertaInvalido("Classifique o risco da ocorrência (RF008) antes de emitir o alerta.", campo="ocorrencia")
        return ocorrencia

    @classmethod
    def previa(cls, codigo) -> dict:
        """Quantidade de destinatários e critério, exibidos antes do envio."""
        ocorrencia = cls._obter(codigo)
        criterio = criterio_para(ocorrencia)
        return {
            "ocorrencia": ocorrencia,
            "criterio": criterio.codigo,
            "total": len(criterio.selecionar(ocorrencia)),
        }

    @classmethod
    def emitir(cls, codigo, *, mensagem: str, responsavel) -> Alerta:
        ocorrencia = cls._obter(codigo)
        autor = ocorrencia.morador
        texto = MensagemDeAlerta(mensagem)
        problemas = texto.problemas(
            nome_do_autor=autor.nome, documentos=(autor.telefone, autor.cpf),
            logradouro=ocorrencia.logradouro, numero=ocorrencia.numero,
        )
        if problemas:
            raise AlertaInvalido(" ".join(problemas), campo="mensagem")

        criterio = criterio_para(ocorrencia)
        destinatarios = criterio.selecionar(ocorrencia)
        with transaction.atomic():
            alerta = Alerta.objects.create(
                ocorrencia=ocorrencia,
                emitido_por=responsavel,
                mensagem=texto.texto,
                risco=ocorrencia.analise.risco,
                criterio=criterio.codigo,
                logradouro=ocorrencia.logradouro,
                total_destinatarios=len(destinatarios),
            )
            Notificacao.objects.bulk_create(
                [
                    Notificacao(
                        destinatario_id=pk, tipo=TipoNotificacao.ALERTA, alerta=alerta, ocorrencia=ocorrencia,
                        mensagem=texto.texto, risco=alerta.risco,
                    )
                    for pk in destinatarios
                ]
            )
        return alerta

    @staticmethod
    def envios_recentes(limite: int = 10) -> list[dict]:
        """Alertas e notificações automáticas mais recentes, com a contagem de leitura."""
        alertas = (
            Alerta.objects.select_related("ocorrencia")
            .annotate(lidas=Count("notificacoes", filter=Q(notificacoes__lida=True)))
            .order_by("-emitido_em")[:limite]
        )
        automaticas = (
            Notificacao.objects.filter(tipo=TipoNotificacao.STATUS)
            .select_related("ocorrencia")
            .order_by("-enviada_em")[:limite]
        )
        envios = [
            {"tipo": "alerta", "protocolo": a.ocorrencia.protocolo, "risco": a.risco, "data": a.emitido_em,
             "total": a.total_destinatarios, "lidas": a.lidas}
            for a in alertas
        ] + [
            {"tipo": "status", "protocolo": n.ocorrencia.protocolo, "risco": "", "data": n.enviada_em,
             "total": 1, "lidas": 1 if n.lida else 0}
            for n in automaticas
        ]
        return sorted(envios, key=lambda e: e["data"], reverse=True)[:limite]
