import uuid

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models import Q


class Perfil(models.TextChoices):
    MORADOR = "MORADOR", "Morador"
    CENTRAL = "CENTRAL", "Central de Segurança"


class Sexo(models.TextChoices):
    MASCULINO = "MASCULINO", "Masculino"
    FEMININO = "FEMININO", "Feminino"
    OUTRO = "OUTRO", "Outro"
    NAO_INFORMADO = "NAO_INFORMADO", "Prefiro não informar"


class UsuarioManager(BaseUserManager):
    """Usado pelo Django e pelos testes. As regras de cadastro ficam nos services."""

    use_in_migrations = True

    def create_user(self, cpf, email, nome, password=None, **campos):
        usuario = self.model(cpf=cpf, email=self.normalize_email(email).lower(), nome=nome, **campos)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario


def caminho_da_foto(instancia, nome_arquivo):
    # O nome do arquivo é gerado pelo sistema (RS007 ²).
    extensao = nome_arquivo.rsplit(".", 1)[-1].lower()
    return f"fotos/{uuid.uuid4().hex}.{extensao}"


class Usuario(AbstractBaseUser):
    """Conta de Morador ou da Central de Segurança (RF001 e RF011)."""

    codigo = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    perfil = models.CharField(max_length=10, choices=Perfil.choices)
    nome = models.CharField(max_length=150)
    cpf = models.CharField(max_length=11, unique=True)
    email = models.EmailField(max_length=254, unique=True)
    telefone = models.CharField(max_length=11)
    data_nascimento = models.DateField(null=True, blank=True)
    sexo = models.CharField(max_length=15, choices=Sexo.choices, blank=True)
    foto = models.FileField(upload_to=caminho_da_foto, max_length=200, blank=True)
    cep = models.CharField(max_length=8, blank=True)
    logradouro = models.CharField(max_length=150, blank=True)
    numero = models.CharField(max_length=10, blank=True)
    complemento = models.CharField(max_length=60, blank=True)
    bairro = models.CharField(max_length=80, blank=True)
    cidade = models.CharField(max_length=80, blank=True)
    uf = models.CharField(max_length=2, blank=True)
    # Coordenadas da residência: usadas só no servidor, para os alertas (RF009 ⁴ e RS009 ¹).
    residencia_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    residencia_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    geocodificado_em = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField("ativa", default=True, db_column="ativo")
    deve_trocar_senha = models.BooleanField(default=False)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    objects = UsuarioManager()

    USERNAME_FIELD = "cpf"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["email", "nome"]

    class Meta:
        db_table = "usuario"
        ordering = ["nome"]
        constraints = [
            models.CheckConstraint(condition=Q(perfil__in=["MORADOR", "CENTRAL"]), name="ck_usuario_perfil"),
            models.CheckConstraint(condition=Q(cpf__regex=r"^[0-9]{11}$"), name="ck_usuario_cpf_digitos"),
            models.CheckConstraint(condition=Q(telefone__regex=r"^[0-9]{11}$"), name="ck_usuario_telefone_digitos"),
            models.CheckConstraint(
                condition=Q(perfil="CENTRAL")
                | (
                    Q(data_nascimento__isnull=False)
                    & ~Q(sexo="")
                    & ~Q(foto="")
                    & Q(cep__regex=r"^[0-9]{8}$")
                    & ~Q(logradouro="")
                    & ~Q(numero="")
                    & ~Q(bairro="")
                    & ~Q(cidade="")
                    & Q(uf__regex=r"^[A-Z]{2}$")
                ),
                name="ck_usuario_morador_completo",
            ),
            models.CheckConstraint(
                condition=Q(residencia_latitude__isnull=True, residencia_longitude__isnull=True)
                | Q(residencia_latitude__isnull=False, residencia_longitude__isnull=False),
                name="ck_usuario_coordenadas_par",
            ),
        ]

    def __str__(self):
        return self.nome

    @property
    def eh_morador(self) -> bool:
        return self.perfil == Perfil.MORADOR

    @property
    def eh_central(self) -> bool:
        return self.perfil == Perfil.CENTRAL

    @property
    def endereco_resumido(self) -> str:
        if not self.logradouro:
            return ""
        return f"{self.logradouro}, {self.numero} · {self.bairro}"
