"""Teste de arquitetura (ADR 0001): toda view herda de django.views.View e usa as_view()."""

import importlib
import inspect

from django.test import SimpleTestCase
from django.urls import URLPattern, URLResolver, get_resolver
from django.views import View

MODULOS_DE_VIEWS = ["core.views", "contas.views", "ocorrencias.views", "notificacoes.views"]


def _padroes(resolvedor):
    for item in resolvedor.url_patterns:
        if isinstance(item, URLResolver):
            yield from _padroes(item)
        elif isinstance(item, URLPattern):
            yield item


class ArquiteturaTest(SimpleTestCase):
    def test_classes_terminadas_em_view_herdam_de_view(self):
        for nome_modulo in MODULOS_DE_VIEWS:
            modulo = importlib.import_module(nome_modulo)
            for nome, classe in inspect.getmembers(modulo, inspect.isclass):
                if nome.endswith("View") and classe.__module__.startswith(nome_modulo.split(".")[0]):
                    with self.subTest(view=nome):
                        self.assertTrue(issubclass(classe, View))
                        self.assertIn(View, inspect.getmro(classe))

    def test_todas_as_rotas_usam_as_view(self):
        for padrao in _padroes(get_resolver()):
            with self.subTest(rota=str(padrao.pattern)):
                self.assertTrue(hasattr(padrao.callback, "view_class"), "A rota aponta para uma função.")
                self.assertTrue(issubclass(padrao.callback.view_class, View))

    def test_services_nao_importam_http(self):
        import pathlib

        raiz = pathlib.Path(__file__).resolve().parents[2]
        for arquivo in raiz.glob("*/services/*.py"):
            texto = arquivo.read_text(encoding="utf-8")
            with self.subTest(arquivo=arquivo.name):
                self.assertNotIn("HttpRequest", texto)
                self.assertNotIn("HttpResponse", texto)
                self.assertNotIn("request.", texto)
