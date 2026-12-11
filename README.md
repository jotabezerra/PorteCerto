# PorteCerto

O PorteCerto é um catálogo para consultar procedimentos da CBHPM e conferir os componentes do valor de referência por edição. A [versão no GitHub Pages](https://jotabezerra.github.io/PorteCerto/) reúne 44.225 registros de dez edições. As abas de valores e downloads mostram os referenciais e as fontes por edição.

## Versão local

Aplicativo local em Python com SQLite. Abra o PowerShell nesta pasta, rode `python servidor.py` e acesse [a tela no navegador](http://127.0.0.1:8000). Selecione uma edição, digite um código como `3.10.02.39-0` ou `31002390` e pressione Enter. **Ver todos** lista os procedimentos da edição. Selecione uma linha para ler a descrição completa e consultar a fonte.

A interface de desktop também está disponível pelo comando `python app.py`.

Na tela web, o botão de tema no cabeçalho alterna entre claro e escuro. A preferência fica salva no navegador. Na primeira visita, o tema acompanha a configuração do sistema.

O aplicativo guarda as edições importadas no banco local `cbhpm.sqlite3`. Os detalhes mostram a página do PDF, contada desde a primeira página do arquivo. Em 2010, **Valor da fonte da edição** exibe o total de honorários com filme da tabela adotada pela Conab Matriz no Edital 001/2019, quando disponível.

Na tela web, a aba **Valores dos portes** mostra os 42 valores e o preço unitário da UCO para a edição selecionada. Na aba **Consulta**, os detalhes mostram o valor do porte e, quando consta a quantidade de UCO, o custo operacional e a soma dos dois. Para 2022, o aplicativo usa a coluna Original do comunicado de outubro de 2022 a setembro de 2023. O valor do convênio depende das regras contratuais.

**Downloads** abre a seção com os PDFs de procedimentos e de valores dos portes de cada edição. Os endereços e as vigências também constam em `referencias_portes.json`.

Nos detalhes, o valor de cada auxiliar é calculado sobre o porte do cirurgião para o procedimento consultado. As edições até 2016 usam 30% para o primeiro auxiliar e 20% para cada um dos demais até o quarto. A partir da edição de 2018, a [Resolução CNHM nº 037/2018](https://amb.org.br/wp-content/uploads/2019/01/RN-CNHM-037_2018.pdf) estabelece 60% para o primeiro, 40% para o segundo e 30% para o terceiro e o quarto.

Na lista de procedimentos, **Auxiliares** mostra a quantidade registrada e **Anestesiologista** mostra a participação e o porte AN quando constam na tabela. O porte 0 indica ausência de participação do anestesiologista. **Sem indicação** corresponde a um traço na tabela, e **Não informado** indica que o campo está ausente do catálogo. [Instruções da CBHPM sobre anestesiologia](https://sbop.com.br/wp-content/uploads/CBHPM-2022_versao-agosto-2023.pdf#page=139)

A consulta também mostra o valor de referência do anestesiologista nas dez edições. O cálculo usa o porte equivalente ao código AN do procedimento. A aba **Valores dos portes** mostra essa equivalência e os valores de AN0 a AN8 para a edição selecionada. O subtotal **Porte + custo operacional** continua restrito a esses dois componentes.

## Fontes das edições importadas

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

O catálogo inicial cobre dez edições. A 1ª e a 2ª edições de 2003 e a edição de 2026 aguardam arquivos completos para importação. Os dados seguem as cópias listadas, com conferência por amostragem. Resoluções e erratas publicadas separadamente ainda precisam ser incorporadas.

## Importar outra edição

Na tela, clique em **Importar CSV**, escolha o arquivo e informe o ano. Use os cabeçalhos `codigo` e `descricao`. As colunas `porte`, `uco`, `auxiliares`, `porte_anestesico` e `valor_referencia` são opcionais. O importador aceita vírgula ou ponto e vírgula como separador. Para decimais com vírgula, prefira ponto e vírgula como separador. Cada edição aceita uma linha por código.

Para reconstruir o catálogo a partir de um dos PDFs exatos da lista em um banco novo, instale `python -m pip install -r requirements-pdf.txt` e execute, por exemplo, `python importar_pdf.py 2016 "C:\caminho\cbhpm-2016.pdf"`. A tela funciona com a biblioteca padrão do Python. O pacote adicional serve para ler os PDFs.

Para reconstruir 2010 com a coluna anestésica, use `python importar_pdf.py 2010 "C:\caminho\conab-2010.pdf" --classificacao-2010 "C:\caminho\cbhpm-2010.pdf"`. Se a tabela da Conab já estiver no banco, omita o primeiro PDF para preencher a coluna anestésica pelo código do procedimento. [Livro da CBHPM 2010 usado no cruzamento](https://drive.google.com/file/d/13XDIeqn-umYgAqU1iGIAN2n8CYsAwHzy/view)

## Versão estática

Rode `python gerar_pages.py` para gerar o site em `dist/`. Para visualizar, rode `python -m http.server 8001 --directory dist` e abra [a prévia local](http://localhost:8001). O GitHub Actions publica essa pasta no GitHub Pages.

Os dados numéricos vêm das edições da CBHPM listadas acima. O site usa o nome correspondente ao código na Tabela 22 da TUSS, que pode diferir do texto da edição. Quando não há correspondência, a consulta mostra o código e os dados da edição, além da página do PDF quando disponível. [Dados Abertos da ANS](https://dadosabertos.ans.gov.br/FTP/PDA/terminologia_unificada_saude_suplementar_TUSS-049/)

Para atualizar o catálogo público a partir do banco local, rode `python exportar_catalogo_pages.py cbhpm.sqlite3 pda-049-tuss.zip`. O arquivo gerado `catalogo_pages.json.gz` é a entrada do build. Os PDFs e a base SQLite ficam na versão local.
