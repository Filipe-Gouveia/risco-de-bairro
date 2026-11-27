from django.core.paginator import Page, Paginator
from django.db.models import Prefetch

from auditoria.models import Evento, Resultado
from auditoria.services import AuditoriaService
from ocorrencias.exceptions import EvidenciaNaoEncontrada, OcorrenciaNaoEncontrada
from ocorrencias.models import Evidencia, Ocorrencia, RegistroHistorico, TipoHistorico
from ocorrencias.services.filtros import FiltrosOcorrencia

POR_PAGINA = 20


class ConsultaOcorrenciaService:
    """Consultas de ocorrências, sempre filtradas pelo que cada perfil pode ver (RNF001 e RS005)."""

    # ---------- Morador (RF005 e RF006) ----------

    @staticmethod
    def listar_do_morador(morador, filtros: FiltrosOcorrencia | None = None, pagina=1) -> Page:
        consulta = Ocorrencia.objects.filter(morador=morador).order_by("-registrada_em", "-id")
        consulta = (filtros or FiltrosOcorrencia()).aplicar(consulta)
        return Paginator(consulta, POR_PAGINA).get_page(pagina)

    @staticmethod
    def recentes_do_morador(morador, limite: int = 2):
        return list(Ocorrencia.objects.filter(morador=morador).order_by("-registrada_em", "-id")[:limite])

    @staticmethod
    def obter_do_morador(codigo, morador) -> Ocorrencia:
        ocorrencia = (
            Ocorrencia.objects.filter(codigo=codigo)
            .prefetch_related("evidencias")
            .first()
        )
        if ocorrencia is None:
            raise OcorrenciaNaoEncontrada()
        if ocorrencia.morador_id != morador.pk:
            # Nega sem mostrar nada do registro e guarda a tentativa (RS005 ⁴).
            AuditoriaService.registrar(Evento.ACESSO_NEGADO, Resultado.NEGADO, usuario=morador,
                                       detalhe=f"ocorrência {codigo}")
            raise OcorrenciaNaoEncontrada()
        return ocorrencia

    @staticmethod
    def historico_para_morador(ocorrencia: Ocorrencia):
        """Somente as mudanças de status com a observação pública, sem notas internas (RF005 ³)."""
        return list(
            ocorrencia.historico.filter(tipo__in=[TipoHistorico.REGISTRO, TipoHistorico.STATUS])
            .order_by("-criado_em", "-id")
            .only("tipo", "valor_novo", "observacao", "criado_em")
        )

    # ---------- Central (RF005, RF007 e RF012) ----------

    @staticmethod
    def listar_para_central(filtros: FiltrosOcorrencia | None = None, pagina=1) -> Page:
        consulta = Ocorrencia.objects.select_related("morador", "analise").order_by("-registrada_em", "-id")
        consulta = (filtros or FiltrosOcorrencia()).aplicar(consulta)
        return Paginator(consulta, POR_PAGINA).get_page(pagina)

    @staticmethod
    def obter_para_central(codigo) -> Ocorrencia:
        ocorrencia = (
            Ocorrencia.objects.filter(codigo=codigo)
            .select_related("morador", "analise", "analise__responsavel", "denuncia")
            .prefetch_related(
                "evidencias",
                Prefetch("historico", queryset=RegistroHistorico.objects.select_related("responsavel")),
            )
            .first()
        )
        if ocorrencia is None:
            raise OcorrenciaNaoEncontrada()
        return ocorrencia

    @staticmethod
    def historico_de_status(ocorrencia: Ocorrencia):
        return [r for r in ocorrencia.historico.all() if r.tipo in (TipoHistorico.REGISTRO, TipoHistorico.STATUS)]

    # ---------- Evidências (RS005 ³ e RS007 ²) ----------

    @classmethod
    def obter_evidencia(cls, codigo_ocorrencia, codigo_evidencia, usuario) -> Evidencia:
        if usuario.eh_central:
            ocorrencia = cls.obter_para_central(codigo_ocorrencia)
        else:
            ocorrencia = cls.obter_do_morador(codigo_ocorrencia, usuario)
        evidencia = Evidencia.objects.filter(ocorrencia=ocorrencia, codigo=codigo_evidencia).first()
        if evidencia is None:
            raise EvidenciaNaoEncontrada()
        return evidencia
