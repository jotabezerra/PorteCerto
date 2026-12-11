import gzip
import json
from pathlib import Path
from shutil import copyfile

from catalogo import formatar_codigo
from exportar_catalogo_pages import ARQUIVO_PUBLICO
from portes import documentos_da_edicao, referencia_da_edicao, valorar_procedimento


RAIZ = Path(__file__).resolve().parent


def salvar_json(caminho, dados):
    caminho.write_text(json.dumps(dados, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')


def gerar():
    saida = RAIZ / 'dist'
    pasta_dados = saida / 'catalogo'
    pasta_dados.mkdir(parents=True, exist_ok=True)
    html = (RAIZ / 'web' / 'index.html').read_text(encoding='utf-8')
    (saida / 'index.html').write_text(
        html.replace('<html lang="pt-BR">', '<html lang="pt-BR" data-modo="estatico">')
        .replace('src="consulta.js"', 'src="consulta.js?v=2"')
        .replace('href="estilo.css"', 'href="estilo.css?v=5"'),
        encoding='utf-8',
    )
    for arquivo in ('estilo.css', 'consulta.js', 'porte-certo.webp'):
        copyfile(RAIZ / 'web' / arquivo, saida / arquivo)
    (saida / '.nojekyll').touch()

    with gzip.open(ARQUIVO_PUBLICO, 'rt', encoding='utf-8') as arquivo:
        catalogo = json.load(arquivo)

    edicoes = []
    for ano_texto, edicao in sorted(catalogo['edicoes'].items(), reverse=True):
        ano = int(ano_texto)
        referencia = referencia_da_edicao(ano)
        resultados = []
        for codigo, porte, uco, auxiliares, anestesia, valor, pagina in edicao['procedimentos']:
            procedimento = {
                'ano': ano, 'codigo': codigo, 'codigo_formatado': formatar_codigo(codigo),
                'descricao': catalogo['descricoes_tuss'].get(codigo),
                'porte': porte, 'uco': uco, 'auxiliares': auxiliares,
                'porte_anestesico': anestesia, 'valor_referencia': valor, 'pagina': pagina,
            }
            resultados.append(dict(procedimento, **valorar_procedimento(procedimento, referencia)))
        edicoes.append({
            'ano': ano, 'fonte': edicao['fonte'],
            'total': len(resultados), 'documentos': documentos_da_edicao(ano),
        })
        salvar_json(pasta_dados / f'{ano}.json', {
            'referencia': referencia, 'resultados': resultados,
            'total': len(resultados), 'por_pagina': 15,
        })
    salvar_json(pasta_dados / 'edicoes.json', edicoes)


if __name__ == '__main__':
    gerar()
