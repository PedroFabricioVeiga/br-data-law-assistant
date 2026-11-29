"""Catalog of the laws in the corpus (official Planalto pages)."""

from br_law_assistant.domain.models import Law

LAWS: tuple[Law, ...] = (
    Law(
        id="lgpd",
        name="Lei Geral de Proteção de Dados Pessoais (LGPD)",
        number="13.709/2018",
        url="https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm",
    ),
    Law(
        id="lai",
        name="Lei de Acesso à Informação (LAI)",
        number="12.527/2011",
        url="https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2011/lei/l12527.htm",
    ),
    Law(
        id="marco-civil",
        name="Marco Civil da Internet",
        number="12.965/2014",
        url="https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2014/lei/l12965.htm",
    ),
)
