import csv
import re
import sqlite3
import unicodedata
from decimal import Decimal, InvalidOperation
from io import StringIO
from pathlib import Path


BANCO = Path(__file__).with_name('cbhpm.sqlite3')


def abrir_banco(caminho=BANCO):
    banco = sqlite3.connect(caminho)
    banco.row_factory = sqlite3.Row
    banco.execute('PRAGMA foreign_keys = ON')
    banco.executescript('''
        CREATE TABLE IF NOT EXISTS edicoes (
            ano INTEGER PRIMARY KEY,
            fonte TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS procedimentos (
            ano INTEGER NOT NULL REFERENCES edicoes (ano),
            codigo TEXT NOT NULL,
            descricao TEXT NOT NULL,
            porte TEXT,
            uco TEXT,
            auxiliares TEXT,
            porte_anestesico TEXT,
            valor_referencia TEXT,
            pagina INTEGER,
            PRIMARY KEY (ano, codigo)
        );
    ''')
    return banco


def normalizar_codigo(texto):
    texto = texto.strip()
    if re.fullmatch(r'[0-9]\.[0-9]{2}\.[0-9]{2}\.[0-9]{2}-[0-9]', texto):
        return texto.replace('.', '').replace('-', '')
    if re.fullmatch(r'[0-9]{8}', texto):
        return texto
    raise ValueError('Informe um código com oito dígitos, com ou sem pontuação.')


def formatar_codigo(codigo):
    return f'{codigo[0]}.{codigo[1:3]}.{codigo[3:5]}.{codigo[5:7]}-{codigo[7]}'


def salvar_edicao(banco, ano, fonte, procedimentos):
    if not 1900 <= ano <= 9999:
        raise ValueError('Informe o ano da edição com quatro dígitos.')
    if not procedimentos:
        raise ValueError('O arquivo não contém procedimentos.')
    with banco:
        try:
            banco.execute('INSERT INTO edicoes VALUES (?, ?)', (ano, fonte))
        except sqlite3.IntegrityError as erro:
            raise ValueError(f'A edição {ano} já está cadastrada.') from erro
        try:
            banco.executemany('''
                INSERT INTO procedimentos (
                    ano, codigo, descricao, porte, uco, auxiliares,
                    porte_anestesico, valor_referencia, pagina
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', ((ano, *item) for item in procedimentos))
        except sqlite3.IntegrityError as erro:
            raise ValueError('A edição contém códigos repetidos ou linhas inválidas.') from erro
    return len(procedimentos)


def decimal_opcional(texto):
    if texto in ('', '-', '–'):
        return None
    if not re.fullmatch(r'(?:[0-9]+|[0-9]{1,3}(?:\.[0-9]{3})+),[0-9]+|[0-9]+(?:\.[0-9]+)?', texto):
        raise ValueError(f'Número inválido: {texto}')
    if ',' in texto:
        texto = texto.replace('.', '').replace(',', '.')
    try:
        return format(Decimal(texto), 'f')
    except InvalidOperation as erro:
        raise ValueError(f'Número inválido: {texto}') from erro


def importar_csv(banco, ano, caminho):
    return importar_csv_dados(banco, ano, caminho.name, caminho.read_bytes())


def importar_csv_dados(banco, ano, fonte, dados):
    try:
        texto = dados.decode('utf-8-sig')
    except UnicodeDecodeError:
        texto = dados.decode('cp1252')

    primeira_linha = texto.splitlines()[0] if texto else ''
    separador = ';' if ';' in primeira_linha else ','
    leitor = csv.DictReader(StringIO(texto, newline=''), delimiter=separador, strict=True)
    cabecalho = leitor.fieldnames or []
    leitor.fieldnames = [
        ''.join(c for c in unicodedata.normalize('NFKD', titulo.strip().lower())
                if not unicodedata.combining(c))
        for titulo in cabecalho
    ]
    if (not {'codigo', 'descricao'}.issubset(leitor.fieldnames)
            or len(set(leitor.fieldnames)) != len(leitor.fieldnames)):
        raise ValueError('O CSV precisa dos cabeçalhos codigo e descricao, sem colunas repetidas.')

    procedimentos = []
    for linha in leitor:
        try:
            if None in linha or None in linha.values():
                raise ValueError('Quantidade de campos diferente da quantidade de colunas.')
            descricao = linha['descricao'].strip()
            if not descricao:
                raise ValueError('Descrição vazia.')
            procedimentos.append((
                normalizar_codigo(linha['codigo']), descricao,
                linha.get('porte', '').strip() or None,
                decimal_opcional(linha.get('uco', '').strip()),
                linha.get('auxiliares', '').strip() or None,
                linha.get('porte_anestesico', '').strip() or None,
                decimal_opcional(linha.get('valor_referencia', '').strip()), None,
            ))
        except ValueError as erro:
            raise ValueError(f'Linha {leitor.line_num}: {erro}') from erro
    return salvar_edicao(banco, ano, fonte, procedimentos)


def consultar(banco, ano, codigo='', *, limite=-1, deslocamento=0):
    if not codigo.strip():
        return banco.execute(
            'SELECT * FROM procedimentos WHERE ano = ? ORDER BY codigo LIMIT ? OFFSET ?',
            (ano, limite, deslocamento),
        )
    return banco.execute(
        'SELECT * FROM procedimentos WHERE ano = ? AND codigo = ?',
        (ano, normalizar_codigo(codigo)),
    )
