const porId = (id) => document.getElementById(id);
const ano = porId('ano');
const anoPortes = porId('ano-portes');
const codigo = porId('codigo');
const corpo = porId('resultados');
const detalhe = porId('detalhe');
const paginacao = porId('paginacao');
const estado = porId('estado');
const dialogo = porId('importacao');
const inteiro = new Intl.NumberFormat('pt-BR');
const reais = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });
const modoEstatico = document.documentElement.dataset.modo === 'estatico';
const catalogos = new Map();
let edicoes = [];
let pagina = 1;
let codigoAtivo = '';
let pedidoBusca;
let pedidoPortes;

const abas = [...document.querySelectorAll('[data-aba]')];
const botaoTema = porId('alternar-tema');
const temaSistema = matchMedia('(prefers-color-scheme: dark)');

function atualizarBotaoTema() {
  const tema = document.documentElement.dataset.tema;
  const escuro = tema ? tema === 'escuro' : temaSistema.matches;
  botaoTema.setAttribute('aria-pressed', String(escuro));
  botaoTema.title = escuro ? 'Ativar modo claro' : 'Ativar modo escuro';
}

botaoTema.addEventListener('click', () => {
  const tema = botaoTema.getAttribute('aria-pressed') === 'true' ? 'claro' : 'escuro';
  document.documentElement.dataset.tema = tema;
  try {
    localStorage.setItem('cbhpm-tema', tema);
  } catch { /* A escolha ainda se aplica à página aberta. */ }
  atualizarBotaoTema();
});
temaSistema.addEventListener('change', atualizarBotaoTema);
atualizarBotaoTema();

function atualizarAba() {
  const destino = location.hash.slice(1);
  const ativa = abas.some((aba) => aba.dataset.aba === destino) ? destino : 'consulta';
  for (const aba of abas) {
    const selecionada = aba.dataset.aba === ativa;
    if (selecionada) aba.setAttribute('aria-current', 'page');
    else aba.removeAttribute('aria-current');
    porId(`painel-${aba.dataset.aba}`).hidden = !selecionada;
  }
  if (ativa === 'portes' && anoPortes.value) buscarPortes();
}

function elemento(tag, texto, classe) {
  const novo = document.createElement(tag);
  novo.textContent = texto;
  if (classe) novo.className = classe;
  return novo;
}

async function api(url, opcoes) {
  if (modoEstatico) return consultarCatalogoEstatico(url, opcoes);
  const resposta = await fetch(url, opcoes);
  const dados = await resposta.json();
  if (!resposta.ok) throw new Error(dados.erro || 'Falha ao acessar o catálogo.');
  return dados;
}

async function consultarCatalogoEstatico(url, opcoes) {
  const { pathname, searchParams } = new URL(url, location.href);
  const ano = searchParams.get('ano');
  const nome = pathname === '/api/edicoes' ? 'edicoes' : ano;
  if (nome !== 'edicoes' && !/^\d{4}$/.test(nome ?? '')) throw new Error('Edição não encontrada.');
  if (!catalogos.has(nome)) {
    const resposta = await fetch(`catalogo/${nome}.json`, opcoes);
    if (!resposta.ok) throw new Error('Não foi possível carregar o catálogo.');
    catalogos.set(nome, await resposta.json());
  }
  const dados = catalogos.get(nome);
  if (pathname === '/api/edicoes') return dados;
  if (pathname === '/api/portes') return dados.referencia;

  const codigo = (searchParams.get('codigo') ?? '').trim();
  if (!codigo) {
    const numeroPagina = Math.max(1, Number(searchParams.get('pagina')) || 1);
    const inicio = (numeroPagina - 1) * dados.por_pagina;
    return { ...dados, resultados: dados.resultados.slice(inicio, inicio + dados.por_pagina) };
  }
  if (!/^(?:\d{8}|\d\.\d{2}\.\d{2}\.\d{2}-\d)$/.test(codigo)) {
    throw new Error('Informe um código com oito dígitos, com ou sem pontuação.');
  }
  const resultados = dados.resultados.filter((item) => item.codigo === codigo.replace(/[.-]/g, ''));
  return { ...dados, resultados, total: resultados.length };
}

function valorReferencia(valor) {
  return valor == null ? '—' : reais.format(valor);
}

function formatarCentavos(centavos) {
  return centavos == null ? '—' : reais.format(centavos / 100);
}

function mostrarReferencia(referencia) {
  porId('fonte-portes').hidden = !referencia;
  if (referencia) {
    porId('periodo-portes').textContent = `${referencia.vigencia} · 1 UCO = ${formatarCentavos(referencia.uco_centavos)}`;
  }
}

function uco(valor) {
  return valor == null ? '—' : valor.replace('.', ',');
}

function textoOpcional(valor) {
  return valor == null || valor === '-' || valor === '–' ? '—' : String(valor);
}

function auxiliaresDaLinha(valor) {
  const texto = valor?.trim();
  if (!texto) return { texto: 'Não informado', classe: 'dado-ausente' };
  if (texto === '-' || texto === '–') return { texto: 'Sem indicação', classe: 'dado-ausente' };
  if (texto === '0') return { texto: '0', classe: 'dado-ausente' };
  return { texto, classe: 'dado-auxiliares' };
}

function anestesiaDaLinha(valor) {
  const texto = valor?.trim().toUpperCase().replace(/^AN\s*/, '');
  if (!texto) return { texto: 'Não informado', classe: 'dado-ausente' };
  if (texto === '-' || texto === '–') return { texto: 'Sem indicação', classe: 'dado-ausente' };
  if (texto === '0') return { texto: 'Não (porte 0)', classe: 'dado-ausente' };
  if (/^[1-8]$/.test(texto)) return { texto: `Sim · AN${texto}`, classe: 'dado-anestesia' };
  return { texto: valor, classe: 'dado-anestesia' };
}

function detalhesDosAuxiliares(item) {
  const quantidade = Number(item.auxiliares);
  if (!Number.isInteger(quantidade) || quantidade < 1) return null;

  const bloco = elemento('section', '', 'auxiliares-detalhe');
  bloco.append(elemento('h4', quantidade === 1 ? '1 auxiliar' : `${quantidade} auxiliares`));
  const valores = item.auxiliares_valorados;
  if (valores.length) {
    const lista = elemento('dl', '', 'valores-auxiliares');
    for (const [indice, auxiliar] of valores.entries()) {
      const linha = document.createElement('div');
      linha.append(elemento('dt', `${indice + 1}º auxiliar · ${auxiliar.percentual}% do porte`),
        elemento('dd', formatarCentavos(auxiliar.valor_centavos)));
      lista.append(linha);
    }
    bloco.append(lista);
  }
  if (valores.length < quantidade) {
    bloco.append(elemento('p', valores.length ? 'Valor indisponível para os auxiliares restantes.' : 'Valores dos auxiliares indisponíveis.', 'nota-auxiliares'));
  }
  return bloco;
}

function mostrarDetalhe(item, linha) {
  detalhe.closest('.detalhe').classList.toggle('tem-procedimento', Boolean(item));
  const selecionada = corpo.querySelector('.selecionado');
  selecionada?.classList.remove('selecionado');
  selecionada?.querySelector('button').removeAttribute('aria-current');
  if (!item) {
    detalhe.replaceChildren(elemento('p', 'Selecione um procedimento para ver os detalhes.', 'detalhe-vazio'));
    return;
  }
  linha.classList.add('selecionado');
  linha.querySelector('button').setAttribute('aria-current', 'true');
  const listaDados = elemento('dl', '', 'dados-detalhe');
  const campos = [
    ['Valor do porte', formatarCentavos(item.porte_centavos), 'valor-destaque'], ['Porte', textoOpcional(item.porte)],
    ['UCO', uco(item.uco)], ['Custo operacional', formatarCentavos(item.custo_centavos)],
  ];
  if (item.valor_referencia != null) {
    campos.push(['Valor da fonte da edição', valorReferencia(item.valor_referencia)]);
  }
  const auxiliares = detalhesDosAuxiliares(item);
  const quantidade = auxiliaresDaLinha(item.auxiliares);
  const anestesia = anestesiaDaLinha(item.porte_anestesico);
  if (!auxiliares) campos.push(['Auxiliares', quantidade.texto, quantidade.classe]);
  campos.push(['Anestesiologista', anestesia.texto, anestesia.classe]);
  if (item.anestesia_valorada) {
    const { equivalencia, valor_centavos: valorAnestesia } = item.anestesia_valorada;
    if (equivalencia) campos.push(['Porte equivalente da anestesia', equivalencia, 'dado-anestesia']);
    campos.push(['Valor do anestesiologista', formatarCentavos(valorAnestesia), 'valor-anestesia']);
  }
  campos.push(['Página do PDF', textoOpcional(item.pagina)]);
  for (const [rotulo, valor, classe] of campos) {
    const dado = elemento('div', '', classe);
    dado.append(elemento('dt', rotulo), elemento('dd', valor));
    listaDados.append(dado);
  }
  detalhe.replaceChildren(
    elemento('p', item.codigo_formatado, 'codigo-detalhe'),
    elemento('h3', item.descricao ?? 'Descrição indisponível na TUSS', 'nome-detalhe'), listaDados,
  );
  if (item.porte_centavos != null && item.custo_centavos != null) {
    const subtotal = elemento('p', '', 'subtotal');
    subtotal.append(elemento('span', 'Porte + custo operacional'),
      elemento('strong', formatarCentavos(item.porte_centavos + item.custo_centavos)));
    detalhe.append(subtotal);
  }
  if (auxiliares) detalhe.append(auxiliares);
}

function mostrarResultados({ resultados, total, por_pagina: porPagina, referencia }) {
  mostrarReferencia(referencia);
  corpo.replaceChildren();
  for (const item of resultados) {
    const linha = document.createElement('tr');
    const celulaCodigo = document.createElement('td');
    const celulaProcedimento = elemento('td', item.descricao ?? 'Descrição indisponível na TUSS');
    const botao = elemento('button', item.codigo_formatado, 'codigo-link');
    botao.type = 'button';
    botao.setAttribute('aria-label', `Detalhes de ${item.codigo_formatado}`);
    celulaCodigo.append(botao);
    const auxiliares = auxiliaresDaLinha(item.auxiliares);
    const anestesia = anestesiaDaLinha(item.porte_anestesico);
    const valorAnestesia = item.anestesia_valorada?.valor_centavos;
    const campos = [
      ['Porte', textoOpcional(item.porte)], ['UCO', uco(item.uco)],
      ['Auxiliares', auxiliares.texto, auxiliares.classe],
      ['Anestesiologista', anestesia.texto, anestesia.classe, valorAnestesia],
      ['Valor do porte', formatarCentavos(item.porte_centavos), 'dado-porte'],
    ];
    const resumo = elemento('dl', '', 'resumo-procedimento');
    for (const [rotulo, texto, classe, valor] of campos) {
      const linhaResumo = elemento('div', '', classe);
      const dado = elemento('dd', texto);
      if (valor != null) dado.append(elemento('span', formatarCentavos(valor), 'valor-anestesia-linha'));
      linhaResumo.append(elemento('dt', rotulo), dado);
      resumo.append(linhaResumo);
    }
    celulaProcedimento.append(resumo);
    linha.append(celulaCodigo, celulaProcedimento, ...campos.map(([, texto, classe, valor]) => {
      const celula = elemento('td', texto, classe);
      if (valor != null) celula.append(elemento('span', formatarCentavos(valor), 'valor-anestesia-linha'));
      return celula;
    }));
    linha.addEventListener('click', () => {
      mostrarDetalhe(item, linha);
      if (matchMedia('(max-width: 1100px)').matches) {
        porId('titulo-detalhe').scrollIntoView({ block: 'nearest' });
      }
    });
    corpo.append(linha);
  }
  const singular = total === 1 ? 'procedimento' : 'procedimentos';
  porId('contagem').textContent = `${inteiro.format(total)} ${singular}`;
  estado.hidden = resultados.length > 0;
  estado.textContent = codigoAtivo ? 'Código ausente nesta edição.' : 'Esta edição está sem procedimentos.';
  paginacao.hidden = Boolean(codigoAtivo) || total === 0;
  porId('anterior').disabled = pagina <= 1;
  porId('proxima').disabled = pagina * porPagina >= total;
  const inicio = inteiro.format((pagina - 1) * porPagina + 1);
  const fim = inteiro.format(Math.min(pagina * porPagina, total));
  porId('faixa').textContent = `${inicio}–${fim} de ${inteiro.format(total)}`;
  const mostrarPrimeiro = resultados.length === 1 || !matchMedia('(max-width: 1100px)').matches;
  mostrarDetalhe(mostrarPrimeiro ? resultados[0] : null, corpo.firstElementChild);
}

async function buscar() {
  pedidoBusca?.abort();
  const pedido = new AbortController();
  pedidoBusca = pedido;
  corpo.replaceChildren();
  mostrarDetalhe();
  porId('contagem').textContent = '';
  estado.hidden = false;
  estado.textContent = 'Carregando…';
  paginacao.hidden = true;
  const edicao = edicoes.find((item) => String(item.ano) === ano.value);
  porId('fonte').textContent = edicao?.fonte || '—';
  if (!edicao) {
    estado.textContent = 'Importe um CSV para cadastrar a primeira edição.';
    return;
  }
  const consulta = new URLSearchParams({ ano: ano.value, codigo: codigoAtivo, pagina });
  try {
    const dados = await api(`/api/procedimentos?${consulta}`, { signal: pedido.signal });
    if (pedido === pedidoBusca) mostrarResultados(dados);
  } catch (erro) {
    if (erro.name !== 'AbortError') estado.textContent = erro.message;
  }
}

function linkDeDownload(url, texto, rotulo) {
  const link = elemento('a', texto, 'link-arquivo');
  link.href = url;
  link.target = '_blank';
  link.rel = 'noopener';
  link.setAttribute('aria-label', rotulo);
  return link;
}

function listarDownloads() {
  const disponiveis = edicoes.filter((item) => item.documentos);
  const linhas = disponiveis.map(({ ano: anoEdicao, documentos }) => {
    const linha = document.createElement('tr');
    const tabela = document.createElement('td');
    const portes = document.createElement('td');
    tabela.append(linkDeDownload(documentos.tabela, 'Baixar tabela', `Baixar tabela CBHPM ${anoEdicao}`));
    portes.append(linkDeDownload(documentos.portes, 'Baixar portes', `Baixar valores dos portes de ${anoEdicao}`),
      elemento('small', anoEdicao === 2022 ? `${documentos.vigencia} · Coluna Original` : documentos.vigencia,
        'vigencia-download'));
    const titulo = elemento('th', anoEdicao, 'ano-download');
    titulo.scope = 'row';
    linha.append(titulo, tabela, portes);
    return linha;
  });
  porId('lista-downloads').replaceChildren(...linhas);
  porId('estado-downloads').hidden = linhas.length > 0;
  porId('estado-downloads').textContent = 'Nenhum documento disponível para download.';
}

async function carregarEdicoes(preferida) {
  const edicaoPortes = anoPortes.value;
  edicoes = await api('/api/edicoes');
  ano.replaceChildren(...edicoes.map((item) => new Option(item.ano, item.ano)));
  anoPortes.replaceChildren(...edicoes.filter((item) => item.documentos).map((item) => new Option(item.ano, item.ano)));
  if ([...anoPortes.options].some((opcao) => opcao.value === edicaoPortes)) anoPortes.value = edicaoPortes;
  if (preferida) ano.value = preferida;
  mostrarReferencia(null);
  porId('total-edicoes').textContent = inteiro.format(edicoes.length);
  porId('total-registros').textContent = inteiro.format(edicoes.reduce((total, item) => total + item.total, 0));
  listarDownloads();
  atualizarAba();
  await buscar();
}

porId('filtros').addEventListener('submit', (evento) => {
  evento.preventDefault();
  pagina = 1;
  codigoAtivo = codigo.value.trim();
  buscar();
});
ano.addEventListener('change', () => {
  pagina = 1;
  codigoAtivo = codigo.value.trim();
  mostrarReferencia(null);
  buscar();
});
porId('ver-todos').addEventListener('click', () => {
  codigo.value = '';
  pagina = 1;
  codigoAtivo = '';
  buscar();
});
porId('anterior').addEventListener('click', () => { pagina -= 1; buscar(); });
porId('proxima').addEventListener('click', () => { pagina += 1; buscar(); });
porId('exemplo-codigo').addEventListener('click', () => {
  location.hash = 'consulta';
  codigo.value = codigoAtivo = '3.10.02.39-0';
  pagina = 1;
  buscar();
});
window.addEventListener('hashchange', atualizarAba);
porId('abrir-portes').addEventListener('click', () => {
  anoPortes.value = ano.value;
  document.querySelector('[data-aba="portes"]').focus({ preventScroll: true });
  window.scrollTo({ top: 0 });
});
anoPortes.addEventListener('change', buscarPortes);

async function buscarPortes() {
  pedidoPortes?.abort();
  const pedido = new AbortController();
  pedidoPortes = pedido;
  const status = porId('estado-portes');
  const tabela = porId('tabela-portes');
  const resumo = porId('resumo-portes');
  tabela.hidden = resumo.hidden = true;
  status.hidden = false;
  status.textContent = anoPortes.value ? 'Carregando os valores…' : 'Nenhuma edição com valores disponíveis.';
  if (!anoPortes.value) return;
  try {
    const { vigencia, fonte, uco_centavos: ucoCentavos, portes, portes_anestesicos: portesAnestesicos } = await api(
      `/api/portes?ano=${encodeURIComponent(anoPortes.value)}`, { signal: pedido.signal },
    );
    if (pedido !== pedidoPortes) return;
    const linhas = Array.from({ length: 14 }, (_, indice) => {
      const numero = indice + 1;
      const linha = document.createElement('tr');
      const rotulo = elemento('th', numero, 'ano-download');
      rotulo.scope = 'row';
      linha.append(rotulo);
      for (const letra of ['A', 'B', 'C']) {
        linha.append(elemento('td', formatarCentavos(portes[`${numero}${letra}`])));
      }
      return linha;
    });
    porId('lista-portes').replaceChildren(...linhas);
    const linhasAnestesia = Object.entries(portesAnestesicos).map(([numero, dados]) => {
      const linha = document.createElement('tr');
      const rotulo = elemento('th', `AN${numero}`);
      rotulo.scope = 'row';
      linha.append(rotulo, elemento('td', textoOpcional(dados.equivalencia)),
        elemento('td', formatarCentavos(dados.valor_centavos)));
      return linha;
    });
    porId('lista-portes-anestesicos').replaceChildren(...linhasAnestesia);
    porId('valor-uco').textContent = formatarCentavos(ucoCentavos);
    porId('vigencia-portes').textContent = vigencia;
    porId('link-portes').href = fonte;
    tabela.hidden = resumo.hidden = false;
    status.hidden = true;
  } catch (erro) {
    if (erro.name !== 'AbortError') status.textContent = erro.message;
  }
}

porId('abrir-importacao').addEventListener('click', () => {
  porId('form-importacao').reset();
  porId('erro-importacao').hidden = true;
  dialogo.showModal();
});
porId('cancelar').addEventListener('click', () => dialogo.close());
dialogo.addEventListener('cancel', (evento) => {
  if (porId('enviar').disabled) evento.preventDefault();
});
porId('form-importacao').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  const arquivo = porId('arquivo').files[0];
  const erroImportacao = porId('erro-importacao');
  const enviar = porId('enviar');
  const cancelar = porId('cancelar');
  erroImportacao.hidden = true;
  enviar.disabled = cancelar.disabled = true;
  enviar.textContent = 'Importando…';
  try {
    const resultado = await api('/api/importar', {
      method: 'POST',
      headers: {
        'X-Edicao': porId('ano-importacao').value,
        'X-Nome-Arquivo': JSON.stringify(arquivo.name).replace(/[^\x20-\x7e]/g, (c) => `\\u${c.charCodeAt(0).toString(16).padStart(4, '0')}`),
      },
      body: arquivo,
    });
    dialogo.close();
    location.hash = 'consulta';
    codigo.value = codigoAtivo = '';
    pagina = 1;
    const aviso = porId('aviso');
    aviso.hidden = false;
    aviso.textContent = `Edição ${resultado.ano} importada com ${inteiro.format(resultado.total)} registro(s).`;
    await carregarEdicoes(resultado.ano);
  } catch (erro) {
    const mensagem = dialogo.open ? erroImportacao : estado;
    mensagem.textContent = erro.message;
    mensagem.hidden = false;
  } finally {
    enviar.textContent = 'Importar edição';
    enviar.disabled = cancelar.disabled = false;
  }
});

atualizarAba();
carregarEdicoes().catch((erro) => {
  estado.textContent = erro.message;
  porId('estado-portes').textContent = 'Não foi possível carregar as edições.';
  porId('estado-downloads').textContent = 'Não foi possível carregar os documentos.';
});
