import json
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


PORTES = tuple(f'{numero}{letra}' for numero in range(1, 15) for letra in 'ABC')
# Quadros das Instruções Gerais de Anestesiologia das edições de 2004 a 2022.
EQUIVALENCIA_ANESTESIA = dict(enumerate(('3A', '3C', '4C', '6B', '7C', '9B', '10C', '12A'), start=1))
with Path(__file__).with_name('referencias_portes.json').open(encoding='utf-8') as arquivo:
    REFERENCIAS = json.load(arquivo)


def referencia_da_edicao(ano):
    referencia = REFERENCIAS.get(str(ano))
    if referencia is None:
        return None
    portes = dict(zip(PORTES, referencia['valores_centavos'], strict=True))
    return {
        'fonte': referencia['fonte'], 'vigencia': referencia['vigencia'],
        'uco_centavos': referencia['uco_centavos'],
        'portes': portes,
        'portes_anestesicos': {
            '0': {'equivalencia': None, 'valor_centavos': 0},
            **{str(numero): {'equivalencia': porte, 'valor_centavos': portes[porte]}
               for numero, porte in EQUIVALENCIA_ANESTESIA.items()},
        },
    }


def documentos_da_edicao(ano):
    referencia = REFERENCIAS.get(str(ano))
    if referencia is None:
        return None
    return {
        'tabela': referencia['tabela'],
        'portes': referencia.get('baixar_portes', referencia['fonte']),
        'vigencia': referencia['vigencia'],
    }


def arredondar_centavos(valor):
    return int(valor.quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def valorar_procedimento(procedimento, referencia):
    if referencia is None:
        return {'porte_centavos': None, 'custo_centavos': None, 'auxiliares_valorados': [], 'anestesia_valorada': None}
    porte = (procedimento['porte'] or '').strip().upper()
    fracao = re.fullmatch(r'(\d+[,.]\d+)\s+DE\s+(\d+[ABC])', porte)
    tabela = referencia['portes']
    valor_porte = tabela.get(porte)
    if fracao and fracao[2] in tabela:
        valor_porte = arredondar_centavos(Decimal(fracao[1].replace(',', '.')) * tabela[fracao[2]])
    uco = procedimento['uco']
    custo = arredondar_centavos(Decimal(uco) * referencia['uco_centavos']) if uco is not None else None
    anestesia = (procedimento['porte_anestesico'] or '').strip().upper().removeprefix('AN').strip()
    return {
        'porte_centavos': valor_porte, 'custo_centavos': custo,
        'auxiliares_valorados': valorar_auxiliares(procedimento['ano'], procedimento['auxiliares'], valor_porte),
        'anestesia_valorada': referencia['portes_anestesicos'].get(anestesia),
    }


def valorar_auxiliares(ano, quantidade, porte_centavos):
    if porte_centavos is None or not quantidade or not re.fullmatch(r'[1-9][0-9]?', quantidade.strip()):
        return []
    # A RN CNHM 037/2018 alterou o item 5.1 para a edição de 2018.
    percentuais = (60, 40, 30, 30) if ano >= 2018 else (30, 20, 20, 20)
    return [
        {'percentual': percentual, 'valor_centavos': arredondar_centavos(Decimal(porte_centavos * percentual) / 100)}
        for percentual in percentuais[:int(quantidade)]
    ]
