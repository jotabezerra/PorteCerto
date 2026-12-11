import argparse
import csv
import gzip
import io
import json
import sqlite3
from pathlib import Path
from zipfile import ZipFile


ARQUIVO_PUBLICO = Path(__file__).with_name('catalogo_pages.json.gz')
TABELA_TUSS = 'pda-049-tabela_22_procedimentos_e_eventos_em_saude.csv'


def exportar(banco, arquivo_tuss):
    with ZipFile(arquivo_tuss) as pacote, pacote.open(TABELA_TUSS) as entrada:
        tabela = csv.DictReader(io.TextIOWrapper(entrada, encoding='utf-8-sig'), delimiter=';')
        descricoes = {linha['CD_TERMO']: linha['NM_TERMO'].strip() for linha in tabela}

    with sqlite3.connect(banco.resolve().as_uri() + '?mode=ro', uri=True) as conexao:
        edicoes = {
            ano: {'fonte': fonte, 'procedimentos': []}
            for ano, fonte in conexao.execute('SELECT ano, fonte FROM edicoes ORDER BY ano')
        }
        codigos = set()
        for ano, codigo, *campos in conexao.execute('''
            SELECT ano, codigo, porte, uco, auxiliares, porte_anestesico, valor_referencia, pagina
            FROM procedimentos
            ORDER BY ano, codigo
        '''):
            edicoes[ano]['procedimentos'].append([codigo, *campos])
            codigos.add(codigo)

    catalogo = {
        'edicoes': edicoes,
        'descricoes_tuss': {codigo: descricoes[codigo] for codigo in sorted(codigos & descricoes.keys())},
    }
    conteudo = json.dumps(catalogo, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    ARQUIVO_PUBLICO.write_bytes(gzip.compress(conteudo, mtime=0))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Exporta os campos públicos do catálogo para o GitHub Pages.')
    parser.add_argument('banco', type=Path, help='Banco SQLite com as edições importadas')
    parser.add_argument('tuss', type=Path, help='Arquivo pda-049-tuss.zip dos Dados Abertos da ANS')
    args = parser.parse_args()
    exportar(args.banco, args.tuss)
