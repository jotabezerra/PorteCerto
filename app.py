import csv
import sqlite3
import tkinter as tk
from contextlib import closing
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from catalogo import abrir_banco, consultar, formatar_codigo, importar_csv


class ConsultaCBHPM(ttk.Frame):
    def __init__(self, janela, banco):
        super().__init__(janela, padding=20)
        self.banco = banco
        self.pack(fill='both', expand=True)
        janela.title('PorteCerto · Consulta CBHPM')
        janela.geometry('1080x590')
        janela.minsize(790, 380)

        filtros = ttk.Frame(self)
        filtros.pack(fill='x', pady=(0, 10))
        ttk.Label(filtros, text='Edição').pack(side='left', padx=(0, 6))
        self.ano = ttk.Combobox(filtros, state='readonly', width=8)
        self.ano.pack(side='left', padx=(0, 18))
        self.ano.bind('<<ComboboxSelected>>', self.buscar)
        ttk.Label(filtros, text='Código').pack(side='left', padx=(0, 6))
        self.codigo = ttk.Entry(filtros, width=17)
        self.codigo.pack(side='left', padx=(0, 6))
        self.codigo.bind('<Return>', self.buscar)
        ttk.Button(filtros, text='Buscar', command=self.buscar).pack(side='left')
        ttk.Button(filtros, text='Ver todos', command=self.ver_todos).pack(side='left', padx=6)
        ttk.Button(filtros, text='Importar CSV', command=self.importar).pack(side='right')

        colunas = (
            ('codigo', 'Código', 97), ('descricao', 'Procedimento', 365),
            ('porte', 'Porte', 60), ('uco', 'UCO', 75),
            ('auxiliares', 'Auxiliares', 70), ('porte_anestesico', 'Porte anest.', 85),
            ('valor_referencia', 'Valor (R$)', 90), ('pagina', 'Pág. PDF', 67),
        )
        area = ttk.Frame(self)
        area.pack(fill='both', expand=True)
        self.tabela = ttk.Treeview(area, columns=[c[0] for c in colunas], show='headings')
        for chave, titulo, largura in colunas:
            self.tabela.heading(chave, text=titulo)
            self.tabela.column(chave, width=largura, stretch=chave == 'descricao')
        rolagem = ttk.Scrollbar(area, command=self.tabela.yview)
        self.tabela.configure(yscrollcommand=rolagem.set)
        rolagem.pack(side='right', fill='y')
        self.tabela.pack(side='left', fill='both', expand=True)

        self.detalhe = ttk.Label(self, wraplength=720, justify='left')
        self.detalhe.pack(anchor='w', pady=(8, 0))
        self.tabela.bind('<<TreeviewSelect>>', self.mostrar_descricao)
        self.situacao = ttk.Label(self)
        self.situacao.pack(anchor='w', pady=(8, 0))
        self.carregar_edicoes()
        self.codigo.focus_set()

    def carregar_edicoes(self, preferida=None):
        self.edicoes = dict(self.banco.execute('SELECT ano, fonte FROM edicoes ORDER BY ano DESC'))
        self.ano.configure(values=list(self.edicoes))
        if self.edicoes:
            self.ano.set(preferida or next(iter(self.edicoes)))
        self.buscar()

    def ver_todos(self):
        self.codigo.delete(0, 'end')
        self.buscar()

    def buscar(self, _evento=None):
        self.tabela.delete(*self.tabela.get_children())
        self.detalhe.configure(text='')
        if not self.ano.get():
            self.situacao.configure(text='Use “Importar CSV” para carregar uma edição.')
            return
        ano = int(self.ano.get())
        try:
            linhas = consultar(self.banco, ano, self.codigo.get()).fetchall()
        except ValueError as erro:
            self.situacao.configure(text=str(erro))
            return
        for linha in linhas:
            self.tabela.insert('', 'end', values=(
                formatar_codigo(linha['codigo']), linha['descricao'], linha['porte'] or '',
                (linha['uco'] or '').replace('.', ','), linha['auxiliares'] or '',
                linha['porte_anestesico'] or '', (linha['valor_referencia'] or '').replace('.', ','),
                linha['pagina'] or '',
            ))
        resumo = f'{len(linhas):,} resultado(s)'.replace(',', '.') if linhas else 'Código ausente nesta edição.'
        self.situacao.configure(text=f'{resumo}  ·  Fonte: {self.edicoes[ano]}')
        if len(linhas) == 1:
            self.detalhe.configure(text=linhas[0]['descricao'])

    def mostrar_descricao(self, _evento):
        selecao = self.tabela.selection()
        if selecao:
            self.detalhe.configure(text=self.tabela.item(selecao[0], 'values')[1])

    def importar(self):
        caminho = filedialog.askopenfilename(parent=self, filetypes=[('Arquivo CSV', '*.csv')])
        if not caminho:
            return
        ano = simpledialog.askinteger('Importar edição', 'Qual é o ano da edição?',
                                      minvalue=1900, maxvalue=9999, parent=self)
        if ano is None:
            return
        try:
            quantidade = importar_csv(self.banco, ano, Path(caminho))
        except (ValueError, OSError, csv.Error, sqlite3.Error) as erro:
            messagebox.showerror('Erro na importação', str(erro), parent=self)
            return
        self.codigo.delete(0, 'end')
        self.carregar_edicoes(ano)
        messagebox.showinfo('Importação concluída', f'{quantidade} procedimentos na edição {ano}.', parent=self)


if __name__ == '__main__':
    with closing(abrir_banco()) as banco:
        janela = tk.Tk()
        ConsultaCBHPM(janela, banco)
        janela.mainloop()
