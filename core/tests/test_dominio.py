import io
import struct
from datetime import date, datetime

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from PIL import Image

from core.dominio.arquivos import validador_de_evidencia, validador_de_foto
from core.dominio.coordenada import Coordenada
from core.dominio.datas import idade_em, subtrair_meses
from core.exceptions import ArquivoInvalido


class CoordenadaTest(SimpleTestCase):
    def test_distancia_de_cerca_de_500_metros(self):
        a = Coordenada(-9.6498, -35.7089)
        b = Coordenada(-9.6498 + 0.0045, -35.7089)
        self.assertAlmostEqual(a.distancia_metros(b), 500, delta=5)

    def test_recusa_latitude_invalida(self):
        with self.assertRaises(ValueError):
            Coordenada(95, 0)

    def test_ou_nada_sem_valores(self):
        self.assertIsNone(Coordenada.ou_nada(None, 1))


class DatasTest(SimpleTestCase):
    def test_subtrair_meses_ajusta_fim_do_mes(self):
        self.assertEqual(subtrair_meses(date(2026, 5, 31), 3), date(2026, 2, 28))
        self.assertEqual(subtrair_meses(datetime(2026, 1, 15), 3), datetime(2025, 10, 15))

    def test_idade(self):
        self.assertEqual(idade_em(date(2008, 11, 25), date(2026, 11, 24)), 17)
        self.assertEqual(idade_em(date(2008, 11, 24), date(2026, 11, 24)), 18)


class ArquivosTest(SimpleTestCase):
    """Formato pelo conteúdo real e remoção de metadados (RS007)."""

    def _jpeg_com_gps(self):
        exif = Image.Exif()
        exif[0x010F] = "MarcaDoCelular"
        saida = io.BytesIO()
        Image.new("RGB", (20, 20), "red").save(saida, "JPEG", exif=exif.tobytes())
        return saida.getvalue()

    def test_foto_jpeg_perde_exif(self):
        conteudo = self._jpeg_com_gps()
        self.assertIn(b"MarcaDoCelular", conteudo)
        resultado = validador_de_foto().validar(SimpleUploadedFile("foto.jpg", conteudo))
        self.assertEqual(resultado.extensao, "jpg")
        self.assertNotIn(b"MarcaDoCelular", resultado.conteudo)

    def test_pdf_com_extensao_de_imagem_e_recusado_como_foto(self):
        with self.assertRaises(ArquivoInvalido):
            validador_de_foto().validar(SimpleUploadedFile("foto.jpg", b"%PDF-1.4 conteudo"))

    def test_executavel_disfarcado_e_recusado(self):
        with self.assertRaises(ArquivoInvalido):
            validador_de_evidencia().validar(SimpleUploadedFile("video.mp4", b"MZ\x90\x00 programa"))

    def test_pdf_e_aceito_como_evidencia(self):
        resultado = validador_de_evidencia().validar(SimpleUploadedFile("doc.pdf", b"%PDF-1.4 conteudo"))
        self.assertEqual(resultado.categoria, "PDF")

    def test_mp4_tem_metadados_apagados_sem_mudar_tamanho(self):
        def caixa(tipo, dados):
            return struct.pack(">I", 8 + len(dados)) + tipo + dados

        video = (caixa(b"ftyp", b"isom\0\0\0\0")
                 + caixa(b"moov", caixa(b"mvhd", b"\1" * 8) + caixa(b"udta", caixa(b"\xa9xyz", b"-09.64-035.70/")))
                 + caixa(b"mdat", b"quadros"))
        resultado = validador_de_evidencia().validar(SimpleUploadedFile("v.mp4", video))
        self.assertEqual(len(resultado.conteudo), len(video))
        self.assertNotIn(b"-09.64", resultado.conteudo)
        self.assertIn(b"quadros", resultado.conteudo)

    def test_imagem_acima_de_15_mb_e_recusada(self):
        grande = b"\x89PNG\r\n\x1a\n" + bytes(15 * 1024 * 1024)
        with self.assertRaisesMessage(ArquivoInvalido, "15 MB"):
            validador_de_foto().validar(SimpleUploadedFile("g.png", grande))
