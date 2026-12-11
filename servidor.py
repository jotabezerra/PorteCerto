import argparse
import csv
import json
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from catalogo import abrir_banco, consultar, formatar_codigo, importar_csv_dados
from portes import documentos_da_edicao, referencia_da_edicao, valorar_procedimento


PASTA_WEB = Path(__file__).with_name('web')
PAGINA = 15
ARQUIVOS = {
    '/': ('index.html', 'text/html'),
    '/estilo.css': ('estilo.css', 'text/css'),
    '/consulta.js': ('consulta.js', 'text/javascript'),
    '/porte-certo.webp': ('porte-certo.webp', 'image/webp'),
}


class ServidorCBHPM(BaseHTTPRequestHandler):
    def enviar(self, codigo, conteudo, tipo):
        self.send_response(codigo)
        self.send_header('Content-Type', tipo if tipo.startswith('image/') else f'{tipo}; charset=utf-8')
        self.send_header('Content-Length', str(len(conteudo)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(conteudo)

    def json(self, conteudo, codigo=200):
        self.enviar(codigo, json.dumps(conteudo, ensure_ascii=False).encode(), 'application/json')

    def pedido_local(self):
        porta = self.server.server_port
        hosts = {f'127.0.0.1:{porta}', f'localhost:{porta}'}
        return self.headers.get('Host') in hosts

    def do_GET(self):
        if not self.pedido_local():
            self.json({'erro': 'Endereço local inválido.'}, 403)
            return
        url = urlsplit(self.path)
        if url.path in ARQUIVOS:
            arquivo, tipo = ARQUIVOS[url.path]
            self.enviar(200, (PASTA_WEB / arquivo).read_bytes(), tipo)
            return
        try:
            with closing(abrir_banco()) as banco:
                if url.path == '/api/edicoes':
                    edicoes = banco.execute('''
                        SELECT e.ano, e.fonte, COUNT(p.codigo) AS total FROM edicoes e
                        LEFT JOIN procedimentos p ON p.ano = e.ano
                        GROUP BY e.ano ORDER BY e.ano DESC
                    ''')
                    self.json([
                        dict(edicao, documentos=documentos_da_edicao(edicao['ano'])) for edicao in edicoes
                    ])
                elif url.path == '/api/procedimentos':
                    self.procedimentos(banco, parse_qs(url.query))
                elif url.path == '/api/portes':
                    ano = int(parse_qs(url.query).get('ano', ['0'])[0])
                    referencia = referencia_da_edicao(ano)
                    if referencia is None:
                        self.json({'erro': 'Valores de porte indisponíveis para esta edição.'}, 404)
                    else:
                        self.json(referencia)
                else:
                    self.json({'erro': 'Página não encontrada.'}, 404)
        except (ValueError, OverflowError) as erro:
            self.json({'erro': str(erro)}, 400)
        except sqlite3.Error:
            self.json({'erro': 'O banco de dados está indisponível.'}, 500)

    def procedimentos(self, banco, parametros):
        ano = int(parametros.get('ano', ['0'])[0])
        pagina = int(parametros.get('pagina', ['1'])[0])
        codigo = parametros.get('codigo', [''])[0].strip()
        if not 1900 <= ano <= 9999 or not 1 <= pagina <= 100_000:
            raise ValueError('Informe uma edição e uma página válidas.')
        if not banco.execute('SELECT 1 FROM edicoes WHERE ano = ?', (ano,)).fetchone():
            self.json({'erro': 'Edição não encontrada.'}, 404)
            return
        referencia = referencia_da_edicao(ano)
        linhas = consultar(banco, ano, codigo, limite=PAGINA, deslocamento=(pagina - 1) * PAGINA)
        resultados = [
            dict(linha, codigo_formatado=formatar_codigo(linha['codigo']),
                 **valorar_procedimento(linha, referencia))
            for linha in linhas
        ]
        total = len(resultados) if codigo else banco.execute(
            'SELECT COUNT(*) FROM procedimentos WHERE ano = ?', (ano,),
        ).fetchone()[0]
        self.json({'resultados': resultados, 'total': total, 'por_pagina': PAGINA, 'referencia': referencia})

    def do_POST(self):
        if self.path != '/api/importar':
            self.json({'erro': 'Página não encontrada.'}, 404)
            return
        origem = self.headers.get('Origin')
        if not self.pedido_local() or origem != f"http://{self.headers.get('Host')}":
            self.json({'erro': 'Abra a página local do catálogo para importar.'}, 403)
            return
        try:
            ano = int(self.headers.get('X-Edicao', '0'))
            nome = json.loads(self.headers.get('X-Nome-Arquivo', 'null'))
            tamanho = int(self.headers.get('Content-Length', '0'))
            if not isinstance(nome, str) or not nome.lower().endswith('.csv'):
                raise ValueError('Selecione um arquivo CSV.')
            if not 0 < tamanho <= 20 * 1024 * 1024:
                raise ValueError('Selecione um CSV de até 20 MB.')
            nome = Path(nome.replace('\\', '/')).name
            with closing(abrir_banco()) as banco:
                quantidade = importar_csv_dados(banco, ano, nome, self.rfile.read(tamanho))
            self.json({'ano': ano, 'total': quantidade}, 201)
        except (ValueError, csv.Error) as erro:
            self.json({'erro': str(erro)}, 400)
        except sqlite3.Error:
            self.json({'erro': 'O banco de dados está indisponível.'}, 500)


if __name__ == '__main__':
    argumentos = argparse.ArgumentParser(description='Abre a consulta CBHPM no navegador.')
    argumentos.add_argument('--porta', type=int, default=8000)
    porta = argumentos.parse_args().porta
    with ThreadingHTTPServer(('127.0.0.1', porta), ServidorCBHPM) as servidor:
        print(f'PorteCerto disponível em http://127.0.0.1:{servidor.server_port}', flush=True)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            pass
