/**
 * API da curadoria do Portfólio de Publicações — usada pela rotina agendada (skill curadoria-portfolio)
 * para ler as indicações pendentes, registrar decisões na planilha e criar rascunhos de e-mail
 * na conta portfolio@, sem depender do navegador.
 *
 * Fica no mesmo projeto de formulario_indicacao.gs (usa FORM_ID, PLANILHA_ID, CURADORIA e SITUACOES).
 *
 * Implantação (uma vez, na conta portfolio@):
 *   1. Rodar gerarChaveCuradoria; copiar a chave do registro de execução para o arquivo local
 *      ~/.config/antc/curadoria.json (nunca para o repositório).
 *   2. Implantar > Nova implantação > App da Web; executar como: eu; acesso: qualquer pessoa.
 *      A chave secreta é o que protege o acesso. Copiar a URL /exec para o mesmo arquivo local.
 *
 * Todas as chamadas são POST com corpo JSON {"chave": "...", "acao": "...", ...}:
 *   pendentes  → indicações com Situação vazia (todas as colunas, mais o número da linha);
 *                com {"incluirPendentes": true}, também as marcadas como Pendente
 *   registrar  → {linha, situacao, chaveZotero, observacao}: grava as colunas de curadoria
 *   rascunho   → {para, assunto, corpo}: cria rascunho no Gmail da conta portfolio@ (não envia)
 */

const PROP_CHAVE = 'CHAVE_CURADORIA';

/** Gera (ou troca) a chave secreta da API e a mostra no registro de execução. */
function gerarChaveCuradoria() {
  const chave = Utilities.getUuid() + Utilities.getUuid().replace(/-/g, '');
  PropertiesService.getScriptProperties().setProperty(PROP_CHAVE, chave);
  Logger.log('Chave da API da curadoria (guarde só no arquivo local): ' + chave);
}

function doPost(e) {
  let pedido;
  try {
    pedido = JSON.parse(e.postData.contents);
  } catch (err) {
    return resposta({ ok: false, erro: 'corpo JSON inválido' });
  }
  const chave = PropertiesService.getScriptProperties().getProperty(PROP_CHAVE);
  if (!chave || pedido.chave !== chave) return resposta({ ok: false, erro: 'chave inválida' });
  try {
    if (pedido.acao === 'pendentes') return resposta({ ok: true, pendentes: lerPendentes(!!pedido.incluirPendentes) });
    if (pedido.acao === 'registrar') return resposta(registrarDecisao(pedido));
    if (pedido.acao === 'rascunho') return resposta(criarRascunho(pedido));
    return resposta({ ok: false, erro: 'ação desconhecida: ' + pedido.acao });
  } catch (err) {
    return resposta({ ok: false, erro: String(err) });
  }
}

/** Sem GET: a chave nunca vai na URL. */
function doGet() {
  return resposta({ ok: false, erro: 'use POST' });
}

function resposta(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function abaRespostas() {
  const form = FormApp.openById(FORM_ID);
  const planilha = SpreadsheetApp.openById(PLANILHA_ID);
  return planilha.getSheets().find(s => s.getFormUrl() && s.getFormUrl().indexOf(form.getId()) >= 0)
    || planilha.getSheets()[0];
}

function lerPendentes(incluirPendentes) {
  const aba = abaRespostas();
  const dados = aba.getDataRange().getDisplayValues();
  const cab = dados[0];
  const iSituacao = cab.indexOf('Situação');
  const iTitulo = cab.indexOf('Título completo');
  if (iSituacao < 0) throw new Error('coluna Situação não encontrada (rode adicionarColunasCuradoria)');
  const saida = [];
  for (let i = 1; i < dados.length; i++) {
    const situacao = String(dados[i][iSituacao]).trim();
    if (!String(dados[i][iTitulo]).trim()) continue;
    if (situacao && !(incluirPendentes && situacao === 'Pendente')) continue;
    const linha = { linha: i + 1, situacao: situacao };
    if (situacao) linha.observacaoAnterior = dados[i][cab.indexOf('Observação da curadoria')];
    cab.forEach((c, j) => { if (c && CURADORIA.indexOf(c) < 0) linha[c] = dados[i][j]; });
    saida.push(linha);
  }
  return saida;
}

function registrarDecisao(p) {
  if (SITUACOES.indexOf(p.situacao) < 0) return { ok: false, erro: 'situação inválida: ' + p.situacao };
  const aba = abaRespostas();
  const cab = aba.getRange(1, 1, 1, aba.getLastColumn()).getValues()[0];
  const col = t => cab.indexOf(t) + 1;
  const linha = Number(p.linha);
  if (!(linha >= 2 && linha <= aba.getLastRow())) return { ok: false, erro: 'linha inválida: ' + p.linha };
  const atual = aba.getRange(linha, col('Situação')).getValue();
  // Não sobrescreve decisão já tomada, salvo Pendente → nova decisão, ou se pedido explicitamente
  if (atual && atual !== 'Pendente' && !p.sobrescrever) {
    return { ok: false, erro: 'linha ' + linha + ' já tem situação "' + atual + '"' };
  }
  aba.getRange(linha, col('Situação')).setValue(p.situacao);
  aba.getRange(linha, col('Chave no Zotero')).setValue(p.chaveZotero || '');
  aba.getRange(linha, col('Data da decisão')).setValue(new Date());
  aba.getRange(linha, col('Observação da curadoria')).setValue(p.observacao || '');
  return { ok: true, linha: linha, situacao: p.situacao };
}

function criarRascunho(p) {
  if (!p.para || !p.assunto || !p.corpo) return { ok: false, erro: 'para, assunto e corpo são obrigatórios' };
  const r = GmailApp.createDraft(p.para, p.assunto, p.corpo, { name: 'Curadoria do Portfólio de Publicações' });
  return { ok: true, rascunho: r.getId() };
}
