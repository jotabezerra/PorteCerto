import json
from pathlib import Path
from shutil import copyfile

from catalogo import formatar_codigo
from portes import REFERENCIAS, documentos_da_edicao, referencia_da_edicao, valorar_procedimento


RAIZ = Path(__file__).resolve().parent
EXEMPLOS = (
    ('90001001', 'Cirurgia de exemplo', '12B', '8.000', '2', '7'),
    ('90001002', 'Procedimento ambulatorial de exemplo', '3A', '1.500', '1', '2'),
    ('90001003', 'Consulta de exemplo', '2B', None, '-', '0'),
)


def salvar_json(caminho, dados):
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def gerar():
    saida = RAIZ / 'dist'
    pasta_dados = saida / 'dados'
    pasta_dados.mkdir(parents=True, exist_ok=True)
    html = (RAIZ / 'web' / 'index.html').read_text(encoding='utf-8')
    (saida / 'index.html').write_text(
        html.replace('<html lang="pt-BR">', '<html lang="pt-BR" data-modo="demonstracao">'),
        encoding='utf-8',
    )
    for arquivo in ('estilo.css', 'consulta.js'):
        copyfile(RAIZ / 'web' / arquivo, saida / arquivo)
    (saida / '.nojekyll').touch()

    edicoes = []
    for ano in sorted(map(int, REFERENCIAS), reverse=True):
        referencia = referencia_da_edicao(ano)
        resultados = []
        for codigo, descricao, porte, uco, auxiliares, anestesia in EXEMPLOS:
            procedimento = {
                'ano': ano, 'codigo': codigo, 'codigo_formatado': formatar_codigo(codigo),
                'descricao': descricao, 'porte': porte, 'uco': uco, 'auxiliares': auxiliares,
                'porte_anestesico': anestesia, 'valor_referencia': None, 'pagina': None,
            }
            resultados.append(dict(procedimento, **valorar_procedimento(procedimento, referencia)))
        edicoes.append({
            'ano': ano, 'fonte': 'Procedimentos fictícios para demonstração',
            'total': len(resultados), 'documentos': documentos_da_edicao(ano),
        })
        salvar_json(pasta_dados / f'{ano}.json', {
            'referencia': referencia, 'resultados': resultados,
            'total': len(resultados), 'por_pagina': 15,
        })
    salvar_json(pasta_dados / 'edicoes.json', edicoes)


if __name__ == '__main__':
    gerar()
