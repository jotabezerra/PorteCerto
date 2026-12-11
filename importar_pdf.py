import argparse
import re
from bisect import bisect_right
from collections import defaultdict
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from catalogo import abrir_banco, decimal_opcional, normalizar_codigo, salvar_edicao


FONTES = {
    2004: ('CBHPM 3ª edição (2004) · Coopercon',
           'fd33ef059dff1669ce1b8175a3e80bdee13cd0f184c733240a703c0d33a59b2e'),
    2005: ('CBHPM 2005 · Portal do Faturamento Hospitalar',
           'cc411563029796a98b79880130e7e7518b63d674958cf78bbc29dcbb5342897e'),
    2008: ('CBHPM 2008 · Portal do Faturamento Hospitalar',
           '42ebd0067a0c5366b1d9fb8faa02c657a31fe19ffd8a077b49f488ee8ba7fa10'),
    2010: ('Conab Matriz · CBHPM 2010 valorada · Edital 001/2019',
           'e832bd2d0bcec51f70ddad6e6859f12e421294b64f96c347186192808484bcd8'),
    2012: ('AMB · CBHPM 2012',
           '0a7f9e462c5a54f2e70159219704e03cc2b0299eaca9202d21f941bc2a9a5db0'),
    2014: ('CBHPM 2014 · Prefeitura de Novo Progresso (PA)',
           'cf734877350a1d611036e7552afb8a71cc47d68ce0c50b4beb7f7dae3f9b63c5'),
    2016: ('CBHPM 2016 · Prefeitura de Mercedes (PR)',
           '8df800ec081783c8a033c1e8e152fa478ab9ae4fdb6134287bee1baf3cca6274'),
    2018: ('CBHPM 2018 · Portal do Faturamento Hospitalar',
           'cbbdb9f57fa4f5aaa63ac1677e3499d1e1afaba86d3ef43cf67970ccca0641ee'),
    2020: ('CBHPM 2020 · PDF hospedado no MedGerency',
           '422515a1d236715ddc76e070fc393c70e91c8bd71e47e2a6ffa68fbe15518f1c'),
    2022: ('CBHPM 2022 · Portal do Faturamento Hospitalar',
           'cc45fd08b46980041764d7dcaa1e6f8fd03b9561fc58e67526b36de10da43e8a'),
}
LIVROS_COM_DIVISORIAS = (2016, 2018, 2020, 2022)
RADIOGRAFIAS = {
    2004: (169, 173, 347, 367, {'incidencias': 275, 'filme': 313, 'porte': 362, 'uco': 408}),
    2005: (173, 177, 377, 397, {'incidencias': 303, 'filme': 342, 'porte': 392, 'uco': 438}),
}
CODIGO = re.compile(r'[0-9]\.[0-9]{2}\.[0-9]{2}\.[0-9]{2}-[0-9]')
PORTE = re.compile(r'(?:(?:[0-9]+[,.][0-9]+) de )?(?:1[0-4]|[1-9])[ABC]|[-–]')
CELULA = re.compile(r'[-–]|[0-9]+(?:[,.][0-9]+)?[ABC]?')
NOTA = re.compile(r'OBE?SERVAÇ|INSTRUÇ|NOTA:', re.IGNORECASE)
COLUNAS = {
    'Porte': 'porte', 'Custo': 'uco', 'Aux.': 'auxiliares', 'Aux': 'auxiliares',
    'Anest.': 'porte_anestesico', 'UR': 'incidencias', 'Inc.': 'incidencias',
    'Incid.': 'incidencias', 'Filme': 'filme',
}


def agrupar_linhas(palavras):
    linhas = []
    for palavra in sorted(palavras, key=lambda w: (w[1], w[0])):
        if not linhas or palavra[1] - linhas[-1][0][1] > 1.5:
            linhas.append([])
        linhas[-1].append(palavra)
    return [sorted(linha, key=lambda w: w[0]) for linha in linhas]


def texto_das_palavras(palavras):
    texto = ' '.join(w[4] for linha in agrupar_linhas(palavras) for w in linha)
    return re.sub(r'\s*\uE000\s*|\s*\uE001\s*',
                  lambda m: 'fi' if '\uE000' in m[0] else 'fl', texto).strip()


def corrigir_ligaduras(pagina, palavras):
    # Alguns PDFs de 2014 mapeiam as ligaduras fi e fl para marcadores.
    glifos = [(g[2], '\uE000' if g[1] == 383 else '\uE001')
              for bloco in pagina.get_texttrace() for g in bloco['chars']
              if g[0] in (33, 8226) and g[1] in (383, 384)]
    for x0, y0, x1, y1, texto, *resto in palavras:
        marcas = iter(ajuste for (x, y), ajuste in sorted(glifos)
                      if x0 - 0.1 <= x <= x1 and y0 <= y <= y1)
        if '•' in texto or '!' in texto:
            texto = re.sub(r'[•!]', lambda m: next(marcas, m[0]), texto)
        yield x0, y0, x1, y1, texto, *resto


def separar_lideres(palavras):
    for x0, y0, x1, y1, texto, *resto in palavras:
        pontilhado = r'\.{2,}|^\.(?=[0-9])'
        if not re.search(pontilhado, texto):
            yield x0, y0, x1, y1, texto, *resto
            continue
        inicio, fim = re.split(pontilhado, texto, maxsplit=1)
        if inicio:
            yield x0, y0, min(x1, x0 + len(inicio) * 4), y1, inicio, *resto
        if fim:
            yield max(x0, x1 - len(fim) * 4), y0, x1, y1, fim, *resto


def identificar_colunas(palavras, ano):
    colunas = {}
    inicio, limite = {2005: (136, 158), 2020: (92, 133)}.get(
        ano, (70, 112) if ano in LIVROS_COM_DIVISORIAS else (67, 97),
    )
    for x0, y0, x1, _, texto, *_ in palavras:
        if inicio < y0 < limite and x0 > 245 and texto in COLUNAS:
            chave = COLUNAS[texto]
            centro = (x0 + x1) / 2
            colunas[chave] = min(centro, colunas.get(chave, centro))
        if ano in LIVROS_COM_DIVISORIAS and inicio < y0 < limite and x0 > 320 and texto == 'Doc.':
            colunas.setdefault('filme', x0)
    return colunas


def ler_celulas(linha, colunas):
    limite = min(colunas.values()) - 17
    dados = defaultdict(list)
    descricao = []
    palavras = list(separar_lideres(linha))
    for indice, palavra in enumerate(palavras):
        centro = (palavra[0] + palavra[2]) / 2
        texto = palavra[4]
        seguintes = [w[4] for w in palavras[indice + 1:indice + 3]]
        fracao = (re.fullmatch(r'[0-9]+,[0-9]+', texto) and len(seguintes) == 2
                  and seguintes[0] == 'de' and PORTE.fullmatch(seguintes[1]))
        if fracao and abs(colunas['porte'] - centro) < 42:
            dados['porte'].append(texto)
        elif texto == 'de' and dados['porte'] and re.fullmatch(r'[0-9]+,[0-9]+', dados['porte'][-1]):
            dados['porte'].append(texto)
        elif centro > limite and CELULA.fullmatch(texto):
            coluna = min(colunas, key=lambda chave: abs(colunas[chave] - centro))
            dados[coluna].append(texto)
        else:
            descricao.append(palavra)
    return descricao, {chave: ' '.join(celulas) for chave, celulas in dados.items()}


def registro(codigo, descricao, valores, pagina):
    uco = valores.get('uco', '')
    return (
        normalizar_codigo(codigo), descricao, valores['porte'], decimal_opcional(uco),
        valores.get('auxiliares'), valores.get('porte_anestesico'), None, pagina.number + 1,
    )


def ler_livro_com_pontilhado(pagina, palavras, colunas, ano):
    codigo = None
    descricao = []
    esquerda, topo, rodape = (66, 161, 645) if ano == 2005 else (40, 96, 580)
    radiografias = RADIOGRAFIAS.get(ano)
    for linha in agrupar_linhas(palavras):
        primeira = linha[0]
        if not topo < primeira[1] < rodape:
            continue
        if primeira[0] < esquerda and CODIGO.fullmatch(primeira[4]):
            codigo = primeira[4] if not any(NOTA.match(w[4]) for w in linha[1:6]) else None
            descricao = []
            linha = linha[1:]
        if codigo:
            colunas_linha = colunas
            if radiografias:
                pagina_inicial, pagina_final, x_inicial, x_final, colunas_alternativas = radiografias
                if pagina_inicial <= pagina.number + 1 <= pagina_final and any(
                    x_inicial < w[0] < x_final and PORTE.fullmatch(w[4]) and len(w[4]) > 1 for w in linha
                ):
                    colunas_linha = colunas_alternativas
            trecho, valores = ler_celulas(linha, colunas_linha)
            descricao.extend(trecho)
            if (ano in (2004, 2005) and codigo.startswith('3.16.02.') and not valores.get('porte')
                    and valores.get('porte_anestesico', '').isdigit()):
                valores['porte'] = '-'
            if PORTE.fullmatch(valores.get('porte', '')):
                yield registro(codigo, texto_das_palavras(descricao), valores, pagina)
                codigo = None


def linhas_com_divisorias(pagina, palavras, margem):
    limites = set()
    for traco in pagina.get_drawings():
        for item in traco['items']:
            if item[0] != 'l':
                continue
            a, b = sorted(item[1:], key=lambda p: p.x)
            if abs(a.y - b.y) > 0.15:
                continue
            if margem == 0:
                borda = a.x < 24 and b.x > 580
            else:
                borda = margem - 2 < a.x < margem + 51 and b.x - a.x > 44
            if borda:
                limites.add(round(a.y, 1))
    grupos = defaultdict(list)
    limites = sorted(limites)
    for palavra in palavras:
        centro = (palavra[1] + palavra[3]) / 2
        grupos[bisect_right(limites, centro)].append(palavra)
    return grupos.values()


def ler_livro_com_divisorias(pagina, palavras, colunas, ano):
    margem = 69 if ano == 2020 else 48
    inicio, fim = (128, 620) if ano == 2020 else (106, 599)
    faixa = [w for w in palavras if inicio < w[1] < fim]
    for linha in linhas_com_divisorias(pagina, faixa, margem):
        codigos = sorted((w for w in linha if margem <= w[0] < margem + 5 and CODIGO.fullmatch(w[4])),
                         key=lambda w: w[1])
        for indice, codigo in enumerate(codigos):
            proximo = codigos[indice + 1][1] if indice + 1 < len(codigos) else fim + 2
            itens = [w for w in linha if w[0] > margem + 47 and codigo[1] - 1.5 <= w[1] < proximo - 1.5]
            descricao = []
            valores = {}
            for trecho in agrupar_linhas(itens):
                partes, dados = ler_celulas(trecho, colunas)
                descricao.extend(partes)
                if PORTE.fullmatch(dados.get('porte', '')):
                    valores = dados
            nome = texto_das_palavras(descricao)
            if valores and nome and not NOTA.match(nome):
                yield registro(codigo[4], nome, valores, pagina)


def ler_conab(pagina, palavras):
    for linha in linhas_com_divisorias(pagina, palavras, margem=0):
        codigos = [w[4] for w in linha if w[0] < 46 and re.fullmatch(r'[0-9]{8}', w[4])]
        if len(codigos) != 1:
            continue
        descricao = texto_das_palavras(w for w in linha if 47 < w[0] < 128)
        if not descricao:
            continue
        porte = texto_das_palavras(w for w in linha if 128 <= w[0] < 172)
        uco = texto_das_palavras(w for w in linha if 229 <= w[0] < 259)
        auxiliares = texto_das_palavras(w for w in linha if 293 <= w[0] < 316)
        valor = texto_das_palavras(w for w in linha if 555 <= w[0] < 585)
        preco = re.fullmatch(r'R\$\s*([\d.,]+)', valor)
        yield (
            codigos[0], descricao, porte or None, decimal_opcional(uco), auxiliares or None,
            None, decimal_opcional(preco[1]) if preco else None, pagina.number + 1,
        )


def extrair_procedimentos(caminho, ano):
    import pymupdf

    dados = caminho.read_bytes()
    if sha256(dados).hexdigest() != FONTES[ano][1]:
        raise ValueError(f'O arquivo não coincide com o PDF de {ano} listado no README.')

    procedimentos = {}
    with pymupdf.open(stream=dados, filetype='pdf') as pdf:
        for pagina in pdf:
            palavras = pagina.get_text('words')
            if ano == 2010:
                registros = ler_conab(pagina, palavras)
            else:
                colunas = identificar_colunas(palavras, ano)
                if 'porte' not in colunas:
                    continue
                if ano == 2014:
                    palavras = corrigir_ligaduras(pagina, palavras)
                if ano in LIVROS_COM_DIVISORIAS:
                    registros = ler_livro_com_divisorias(pagina, palavras, colunas, ano)
                else:
                    registros = ler_livro_com_pontilhado(pagina, palavras, colunas, ano)
            for item in registros:
                # Algumas linhas aparecem mais de uma vez nas fontes impressas.
                procedimentos[item[0]] = item
    if ano == 2008 and '30602300' not in procedimentos and '30602319' in procedimentos:
        # A edição de 2008 posiciona o porte da ressecção na linha seguinte.
        procedimentos['30602300'] = (
            '30602300', 'Ressecção dos ductos principais da mama - unilateral',
            '5B', None, '1', '3', None, 58,
        )
        procedimentos['30602319'] = (
            '30602319', 'Retirada da válvula após colocação de expansor permanente',
            '4C', None, '1', '3', None, 58,
        )
    if ano == 2008 and '40814076' in procedimentos:
        # Nesta linha, a célula de filme está ausente e os valores avançam uma coluna à esquerda.
        codigo, descricao, *_, pagina = procedimentos['40814076']
        procedimentos[codigo] = (codigo, descricao, '7C', None, '1', '5', None, pagina)
    return list(procedimentos.values())


def extrair_anestesia_2010(caminho):
    import pymupdf

    dados = caminho.read_bytes()
    if sha256(dados).hexdigest() != 'e1eb75a5f6e2fe03a74354f127dbe8df30ee024b9d99b1dee361d4d8f5a6df70':
        raise ValueError('Selecione o livro da CBHPM 2010 indicado no README.')
    portes = {}
    with pymupdf.open(stream=dados, filetype='pdf') as pdf:
        for pagina in pdf:
            palavras = pagina.get_text('words')
            colunas = identificar_colunas(palavras, 2010)
            if 'porte' not in colunas or 'porte_anestesico' not in colunas:
                continue
            for codigo, _, _, _, _, anestesia, *_ in ler_livro_com_pontilhado(pagina, palavras, colunas, 2010):
                if anestesia in ('0', '1', '2', '3', '4', '5', '6', '7', '8', '-', '–'):
                    portes[codigo] = anestesia
    return portes


def main():
    argumentos = argparse.ArgumentParser(description='Importa um dos PDFs de CBHPM listados no README.')
    argumentos.add_argument('ano', choices=list(FONTES), type=int)
    argumentos.add_argument('pdf', type=Path, nargs='?')
    argumentos.add_argument('--classificacao-2010', type=Path, help='Livro da CBHPM 2010 para incorporar os portes anestésicos.')
    args = argumentos.parse_args()
    if args.classificacao_2010 and args.ano != 2010:
        argumentos.error('O livro complementar é exclusivo da edição de 2010.')
    if not args.pdf and not args.classificacao_2010:
        argumentos.error('Informe um PDF ou --classificacao-2010.')
    portes = extrair_anestesia_2010(args.classificacao_2010) if args.classificacao_2010 else {}
    complemento = ' · Portes anestésicos do livro CBHPM 2010'
    if not args.pdf:
        with closing(abrir_banco()) as banco, banco:
            if banco.execute('SELECT 1 FROM edicoes WHERE ano = 2010').fetchone() is None:
                argumentos.error('Importe a tabela valorada de 2010 antes de complementá-la.')
            atualizados = banco.executemany('''
                UPDATE procedimentos SET porte_anestesico = ?
                WHERE ano = 2010 AND codigo = ? AND porte_anestesico IS NULL
            ''', ((porte, codigo) for codigo, porte in portes.items())).rowcount
            banco.execute('UPDATE edicoes SET fonte = fonte || ? WHERE ano = 2010 AND instr(fonte, ?) = 0',
                          (complemento, complemento))
        print(f'{atualizados} portes anestésicos incorporados à edição 2010.')
        return
    procedimentos = extrair_procedimentos(args.pdf, args.ano)
    fonte = FONTES[args.ano][0]
    if portes:
        procedimentos = [(*item[:5], portes.get(item[0]), *item[6:]) for item in procedimentos]
        fonte += complemento
    with closing(abrir_banco()) as banco:
        quantidade = salvar_edicao(banco, args.ano, fonte, procedimentos)
    print(f'{quantidade} procedimentos importados na edição {args.ano}.')


if __name__ == '__main__':
    main()
