<div align="center">

<a href="https://jotabezerra.github.io/PorteCerto/">
  <img src="./docs/logo-portecerto.webp" alt="Logo do PorteCerto" width="280">
</a>

### Consulta de procedimentos e valores de referência da CBHPM

44.225 registros em 10 edições, com busca por código e consulta de portes e valores da equipe.

[![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![GitHub Pages](https://img.shields.io/badge/Deploy-GitHub%20Pages-222?logo=github&logoColor=white)](#publicação-no-github-pages)

**[Funcionalidades](#funcionalidades)** ·
**[Executar localmente](#executar-localmente)** ·
**[Publicação](#publicação-no-github-pages)** ·
**[Fontes](#fontes-das-edições)**

**[Abrir o PorteCerto](https://jotabezerra.github.io/PorteCerto/)**

**Desenvolvido por [João Pedro da Silva Bezerra](https://github.com/jotabezerra)**<br />
[Portfólio](https://jotabezerra.com.br/) ·
[GitHub](https://github.com/jotabezerra) ·
[LinkedIn](https://www.linkedin.com/in/jo%C3%A3o-pedro-da-silva-bezerra-14562a376/)

</div>

---

## Sobre o projeto

Criei o PorteCerto para facilitar uma consulta comum no faturamento médico. Você digita o código, escolhe a edição da CBHPM e confere na mesma tela o porte, a equipe e os valores de referência daquele procedimento.

> A versão pública abre com o catálogo completo das dez edições. Use a versão local em Python e SQLite para importar suas próprias tabelas.

## Funcionalidades

| Aba | O que você encontra |
| --- | --- |
| **Consulta** | Busca por código ou lista completa da edição. Nos detalhes, veja o porte, a UCO, o custo operacional, a quantidade de auxiliares e o valor de cada um, além do porte e do valor de referência do anestesiologista, quando disponíveis. |
| **Valores dos portes** | Os 42 subportes, o valor unitário da UCO e a equivalência e a valoração dos portes anestésicos de AN0 a AN8. |
| **Downloads** | Links para os PDFs de procedimentos e para os comunicados de valores por edição. |

**Uma consulta para testar.** Selecione **2012** e busque **`3.10.02.39-0`** ou **`31002390`**. A gastroplastia por videolaparoscopia aparece com dois auxiliares e porte anestésico **AN7**, com referência de **R$ 1.072,75** para o anestesiologista.

### Como os valores são calculados

- **Porte e UCO.** O custo operacional é a quantidade de UCO multiplicada pelo valor unitário da edição. O subtotal **Porte + custo operacional** soma esses dois componentes. Em 2022, a aplicação usa a coluna **Original** do comunicado vigente de outubro de 2022 a setembro de 2023. O pagamento do convênio depende do contrato. [Referenciais por edição](referencias_portes.json)
- **Auxiliares.** O cálculo usa o porte do cirurgião. Nas edições até 2016, aplica 30% para o primeiro e 20% para cada um dos demais até o quarto. A partir de 2018, aplica 60% para o primeiro, 40% para o segundo e 30% para o terceiro e o quarto. [Resolução CNHM nº 037/2018](https://amb.org.br/wp-content/uploads/2019/01/RN-CNHM-037_2018.pdf)
- **Anestesiologista.** O valor de referência segue o porte equivalente ao código AN na edição selecionada. **AN0** indica ausência de participação, **Sem indicação** corresponde ao traço na tabela e **Não informado** indica campo ausente. [Instruções da CBHPM sobre anestesiologia](https://sbop.com.br/wp-content/uploads/CBHPM-2022_versao-agosto-2023.pdf#page=139)

## Tecnologias

| Camada | Tecnologias |
| --- | --- |
| Interface web | HTML, CSS e JavaScript |
| Catálogo e cálculos | Python, SQLite e `Decimal` da biblioteca padrão |
| Interface desktop | Tkinter |
| Importação de PDFs | PyMuPDF |
| Publicação | GitHub Actions e GitHub Pages |

## Estrutura do repositório

```text
.
├── .github/workflows/pages.yml  # Publicação no GitHub Pages
├── docs/                       # Identidade visual do README
├── web/                        # Interface web e seus arquivos estáticos
├── app.py                      # Interface desktop
├── servidor.py                 # Servidor e API local
├── catalogo.py                  # Consultas e importação de CSV no SQLite
├── portes.py                    # Cálculos de portes, equipe e UCO
├── importar_pdf.py              # Importação das edições em PDF
├── referencias_portes.json      # Valores e fontes por edição
├── catalogo_pages.json.gz       # Dados para gerar o site público
├── exportar_catalogo_pages.py   # Exportação do catálogo público
└── gerar_pages.py               # Geração do site estático
```

## Executar localmente

### Pré-requisitos

Use Python 3.12, a versão usada no build do projeto. A versão web roda com a biblioteca padrão. O PyMuPDF é necessário para importar PDFs.

### 1. Abra a prévia do catálogo público

Você pode usar o catálogo público completo em uma prévia local, sem importar os PDFs. Na pasta do projeto, execute os comandos abaixo e abra [a prévia no navegador](http://localhost:8001).

```powershell
python gerar_pages.py
python -m http.server 8001 --directory dist
```

### 2. Use o servidor local para importar edições

Para importar e consultar suas próprias edições no SQLite, rode `python servidor.py` e abra [a versão local](http://127.0.0.1:8000). O banco `cbhpm.sqlite3` começa vazio em um clone novo. A interface de desktop abre com `python app.py`. Use `Ctrl+C` para encerrar o servidor.

Na tela web, o botão no cabeçalho alterna entre claro e escuro. Na primeira visita, a página acompanha o tema do sistema e depois guarda sua preferência.

## Publicação no GitHub Pages

A cada envio para a branch `main`, o GitHub Actions executa `python gerar_pages.py` e publica a pasta `dist/`. O repositório inclui `catalogo_pages.json.gz` com os dados usados na geração do site. Os PDFs e o banco SQLite ficam na versão local. [Workflow de publicação](.github/workflows/pages.yml)

Para atualizar o catálogo público a partir do banco local, rode `python exportar_catalogo_pages.py cbhpm.sqlite3 pda-049-tuss.zip`.

## API local

| Método | Endpoint | Descrição |
| --- | --- | --- |
| `GET` | `/api/edicoes` | Lista as edições importadas. |
| `GET` | `/api/procedimentos?ano=2012&codigo=31002390` | Busca um código na edição. Sem o código, a consulta é paginada. |
| `GET` | `/api/portes?ano=2012` | Retorna o referencial de portes, UCO e anestesia da edição. |
| `POST` | `/api/importar` | Recebe o CSV enviado pela tela local. |

## Fontes das edições

| Edição | Fonte |
| --- | --- |
| 2004 | [3ª edição, Coopercon](https://coopercon.coop.br/pdf/cbhpm/Faturamento_Tabela%20de%20Honor%C3%A1rio%20M%C3%A9dico_CBHPM_CBHPM%203%C2%AA%20Edicao%202004.pdf) |
| 2005 | [4ª edição, Portal do Faturamento Hospitalar](https://drive.google.com/file/d/1bcGroRoeSv5K7ajv8P4DLbZm0B7ZQqg2/view?usp=sharing) |
| 2008 | [5ª edição, Portal do Faturamento Hospitalar](https://drive.google.com/file/d/1rRO24RgkEU5TgyHTRpgrQZHpTpwrN5rf/view?usp=sharing) |
| 2010 | [Conab Matriz, tabela valorada](https://www.gov.br/conab/pt-br/acesso-a-informacao/licitacoes-e-contratos/editais-de-chamamento/suregs/matriz/edital-de-chamamento-publico-conab-matriz-df-ndeg-001-2019/tabela-cbhpm-2010-valorada-adotada-pela-conab-matriz/@@download/file) |
| 2012 | [Arquivo da AMB](https://arquivos.amb.org.br/_downloads/cbhpm_2012.pdf) |
| 2014 | [Prefeitura de Novo Progresso (PA)](https://novoprogresso.pa.gov.br/wp-content/uploads/2019/05/tabela-procedimentos-m%C3%A9dicos-AMB-CBHPM-2014.pdf) |
| 2016 | [Prefeitura de Mercedes (PR)](https://www.mercedes.pr.gov.br/arquivos/licitacoes/152059524795799038.pdf) |
| 2018 | [Portal do Faturamento Hospitalar](https://drive.google.com/file/d/1z3eTkQsyZg0XschF_CvmhDeKCsf0TfSl/view?usp=sharing) |
| 2020 | [MedGerency](https://medgerency.com.br/plataforma/downloads/tabelas/cbhpm_2020.pdf) |
| 2022 | [Portal do Faturamento Hospitalar](https://drive.google.com/file/d/19W_1VAWkktj0Jqv9zcNiDUtxErTnpDYF/view?usp=sharing) |

Na versão pública, códigos e valores vêm das edições acima. As descrições disponíveis vêm da Tabela 22 da TUSS e podem diferir da redação da edição. Quando o código não tem correspondência na TUSS, os demais dados continuam disponíveis. Quando há referência de página, a contagem começa na primeira página do arquivo. Na edição de 2010, **Valor da fonte da edição** mostra o total de honorários com filme da tabela valorada da Conab, quando disponível. [Dados Abertos da ANS](https://dadosabertos.ans.gov.br/FTP/PDA/terminologia_unificada_saude_suplementar_TUSS-049/)

## Importar outra edição

Na tela, clique em **Importar CSV**, escolha o arquivo e informe o ano. Use os cabeçalhos `codigo` e `descricao`. As colunas `porte`, `uco`, `auxiliares`, `porte_anestesico` e `valor_referencia` são opcionais. O importador aceita vírgula ou ponto e vírgula como separador. Para decimais com vírgula, prefira ponto e vírgula como separador. Cada edição aceita uma linha por código.

Para reconstruir o catálogo a partir de um dos PDFs exatos da lista em um banco novo, instale `python -m pip install -r requirements-pdf.txt` e execute, por exemplo, `python importar_pdf.py 2016 "C:\caminho\cbhpm-2016.pdf"`. A tela funciona com a biblioteca padrão do Python. O pacote adicional serve para ler os PDFs.

Para reconstruir 2010 com a coluna anestésica, use `python importar_pdf.py 2010 "C:\caminho\conab-2010.pdf" --classificacao-2010 "C:\caminho\cbhpm-2010.pdf"`. Se a tabela da Conab já estiver no banco, omita o primeiro PDF para preencher a coluna anestésica pelo código do procedimento. [Livro da CBHPM 2010 usado no cruzamento](https://drive.google.com/file/d/13XDIeqn-umYgAqU1iGIAN2n8CYsAwHzy/view)

## Limitações do catálogo

Os dados foram conferidos por amostragem. As duas edições de 2003 e a de 2026 aguardam arquivos completos. Resoluções e erratas avulsas ainda precisam ser incorporadas.
