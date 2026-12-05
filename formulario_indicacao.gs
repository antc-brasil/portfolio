/**
 * Cria o formulário "Portfólio de Publicações — Indicação de material" no Google Forms,
 * com as respostas indo para uma planilha de curadoria.
 *
 * Como usar (conta Google da ANTC):
 *   1. Acesse https://script.google.com e clique em "Novo projeto".
 *   2. Apague o conteúdo do editor, cole este arquivo inteiro e salve.
 *   3. Escolha a função criarFormulario e clique em "Executar"; autorize o acesso.
 *   4. O registro de execução mostra o link público do formulário (para o botão
 *      "Indicar material para o portfólio") e o link de edição.
 *
 * Os campos seguem o que a curadoria precisa para cadastrar o item no Zotero:
 * identificador (DOI/ISBN/link), metadados, Auditor(es) no formato do campo Extra
 * — "Nome Completo (SIGLA)" — e o Tipo das teses — "Natureza (Grau em Curso)".
 */
const FORM_TITULO = 'Portfólio de Publicações — Indicação de material';
const FORM_DESCRICAO =
  'Indique uma publicação de autoria de Auditor(a) de Controle Externo de Tribunal de Contas ' +
  'para o Portfólio de Publicações dos Auditores de Controle Externo. A inclusão depende de análise da curadoria da ANTC. ' +
  'O portfólio reúne apenas as referências e o link para a publicação original; não hospedamos arquivos.\n\n' +
  'Tempo estimado: 3 minutos. Se a obra tiver DOI ou ISBN, os demais dados da publicação são opcionais.';
const FORM_CONFIRMACAO =
  'Obrigado! Sua indicação foi recebida e será analisada pela curadoria do Portfólio de Publicações. ' +
  'Se precisarmos de alguma informação, entraremos em contato pelo e-mail informado.';
// Formulário e planilha já criados na conta da ANTC (usados por atualizarNome)
const PLANILHA_NOME = 'Portfólio de Publicações — Indicações recebidas';
const FORM_ID = '1HyyyFxRngc0Dxf71M9-pM9JrMbleeOwSe2GSGOeAAZ0';
const PLANILHA_ID = '1VwgD1fDXBtsPoKkht3ce8PFYIewhR6aaC2pH1sfKgmg';

function criarFormulario() {
  const form = FormApp.create(FORM_TITULO);
  form.setDescription(FORM_DESCRICAO);
  form.setCollectEmail(true);
  // Conta Google Workspace: sem isto, só usuários do domínio da ANTC conseguem responder
  form.setRequireLogin(false);
  form.setAllowResponseEdits(false);
  form.setLimitOneResponsePerUser(false);
  form.setProgressBar(true);
  form.setConfirmationMessage(FORM_CONFIRMACAO);

  const url = /^https?:\/\/\S+$/;
  const validaUrl = FormApp.createTextValidation()
    .requireTextMatchesPattern(url.source).setHelpText('Informe um link completo, começando por http:// ou https://').build();

  // Página única, na versão simplificada adotada em nov/2026 (volume/páginas, grau, resumo,
  // palavras-chave e cargo saíram: a curadoria completa esses dados na fonte, pelo link)
  form.addTextItem().setTitle('Responsável pela indicação').setHelpText('Seu nome completo').setRequired(true);
  form.addMultipleChoiceItem().setTitle('Sua relação com a publicação')
    .setHelpText('Aviso: o portfólio reúne somente publicações de autoria de associados')
    .setChoiceValues(['Sou autor(a) ou coautor(a) da publicação', 'Estou indicando publicação de terceiro(s)'])
    .setRequired(true);
  form.addListItem().setTitle('Tipo de publicação').setRequired(true)
    .setChoiceValues(['Artigo de opinião (portal, jornal, blog)', 'Artigo de periódico', 'Livro', 'Capítulo de livro',
      'Tese', 'Dissertação', 'Monografia / TCC', 'Outro']);
  form.addTextItem().setTitle('Título completo').setRequired(true)
    .setHelpText('Inclua o subtítulo, se houver (ex.: "Título: subtítulo").');
  adicionarAno(form);
  form.addParagraphTextItem().setTitle(AUDITORES_TITULO).setRequired(true)
    .setHelpText(AJUDA.auditores).setValidation(validacaoAuditores());
  form.addTextItem().setTitle(DOI_TITULO).setHelpText(AJUDA.doi);
  form.addTextItem().setTitle(LINK_TITULO).setRequired(true).setValidation(validaUrl).setHelpText(AJUDA.link);
  form.addTextItem().setTitle(ONDE_TITULO).setRequired(true)
    .setHelpText('Nome do periódico, da editora, da instituição de ensino ou do portal');
  form.addTextItem().setTitle(PAGINAS_TITULO).setHelpText(AJUDA.paginas);
  form.addCheckboxItem().setTitle('Declarações').setRequired(true)
    .setChoiceValues([
      'Estou ciente de que o portfólio reúne somente publicações de autoria de Auditor(a) de Controle Externo que seja associado à ANTC.',
      'Estou ciente de que o portfólio publica apenas os dados bibliográficos e o link para a publicação original.',
      'Autorizo o uso do meu nome e e-mail pela ANTC exclusivamente para contato sobre esta indicação.'])
    .setValidation(FormApp.createCheckboxValidation().requireSelectExactly(3)
      .setHelpText('Marque as três declarações para enviar.').build());
  form.addParagraphTextItem().setTitle('Observações para a curadoria (opcional)');

  // Respostas em planilha, para a curadoria acompanhar e registrar a decisão
  const planilha = SpreadsheetApp.create(PLANILHA_NOME);
  form.setDestination(FormApp.DestinationType.SPREADSHEET, planilha.getId());

  Logger.log('Link público (use no botão da página): ' + form.getPublishedUrl());
  Logger.log('Link para editar o formulário: ' + form.getEditUrl());
  Logger.log('Planilha de respostas: ' + planilha.getUrl());
}

const ANO_TITULO = 'Ano de publicação';

/** Pergunta do ano (4 dígitos), usada na criação e em incluirAno. */
function adicionarAno(form) {
  return form.addTextItem().setTitle(ANO_TITULO).setRequired(true)
    .setHelpText('Ano em que a obra foi publicada, com 4 dígitos. Ex.: 2025')
    .setValidation(FormApp.createTextValidation().requireTextMatchesPattern('^(19|20)\\d{2}$')
      .setHelpText('Informe o ano com 4 dígitos.').build());
}

/**
 * Inclui a pergunta do ano no formulário já existente, logo depois de "Título completo"
 * (a pergunta tinha saído na simplificação de nov/2026). Pode rodar mais de uma vez:
 * se a pergunta já existir, não faz nada. As respostas antigas não mudam.
 */
function incluirAno() {
  const form = FormApp.openById(FORM_ID);
  const itens = form.getItems();
  if (itens.some(i => i.getTitle() === ANO_TITULO)) { Logger.log('A pergunta do ano já existe.'); return; }
  const titulo = itens.find(i => i.getTitle() === 'Título completo');
  if (!titulo) throw new Error('Pergunta "Título completo" não encontrada.');
  const ano = adicionarAno(form);
  form.moveItem(ano.getIndex(), titulo.getIndex() + 1);
  Logger.log('Pergunta do ano incluída na posição ' + (titulo.getIndex() + 2) + '.');
}

// Ajustes de dez/2026, após a primeira rodada de curadoria (links de edição inteira,
// nomes abreviados, coautores auditores omitidos e falta das páginas de artigos)
const AUDITORES_TITULO = 'Auditor(es) autor(es) e respectivo tribunal de contas';
const DOI_TITULO = 'DOI ou ISBN (se houver)';
const LINK_TITULO = 'Link para a publicação';
const ONDE_TITULO = 'Onde foi publicada';
const PAGINAS_TITULO = 'Páginas inicial e final (artigos e capítulos)';
const AJUDA = {
  auditores: 'Um por linha, com o nome completo e a sigla do tribunal entre parênteses. ' +
    'Inclua todos os coautores que sejam Auditores de Controle Externo. Ex.: Maria da Silva Souza (TCE-PA)',
  doi: 'DOI do artigo ou ISBN do livro. Se não houver, informe o ISSN da revista. ' +
    'O ISBN fica na ficha catalográfica, no verso da folha de rosto.',
  link: 'Endereço da página do próprio artigo ou capítulo — não da edição inteira, do PDF do número ' +
    'completo nem da lista de edições. Para livros, teses e dissertações: página da editora ou do repositório.',
  paginas: 'Opcional. Ex.: 89-99. Ajuda a localizar a obra quando ela está dentro de uma revista ou coletânea.',
};

/** Cada linha: "Nome (SIGLA)"; sigla de 2 a 8 caracteres, letras maiúsculas e hífen (TCU, TCE-SP, TCDF). */
function validacaoAuditores() {
  const linha = '[^()\\n]+\\([A-Z][A-Z-]{1,7}\\)[ \\t]*';
  return FormApp.createParagraphTextValidation()
    .requireTextMatchesPattern('^' + linha + '(\\r?\\n' + linha + ')*\\s*$')
    .setHelpText('Use uma linha por auditor(a), no formato Nome completo (SIGLA). Ex.: Maria da Silva Souza (TCE-PA)')
    .build();
}

/**
 * Aplica ao formulário no ar os ajustes de dez/2026: novos textos de ajuda, validação do campo de
 * auditores e a pergunta opcional das páginas, logo depois de "Onde foi publicada".
 * Pode rodar mais de uma vez. As respostas antigas não mudam.
 */
function ajustarFormulario() {
  const form = FormApp.openById(FORM_ID);
  const itens = form.getItems();
  const achar = titulo => {
    const item = itens.find(i => i.getTitle() === titulo);
    if (!item) throw new Error('Pergunta "' + titulo + '" não encontrada.');
    return item;
  };
  achar(AUDITORES_TITULO).asParagraphTextItem().setHelpText(AJUDA.auditores).setValidation(validacaoAuditores());
  achar(DOI_TITULO).setHelpText(AJUDA.doi);
  achar(LINK_TITULO).setHelpText(AJUDA.link);
  if (!itens.some(i => i.getTitle() === PAGINAS_TITULO)) {
    const paginas = form.addTextItem().setTitle(PAGINAS_TITULO).setHelpText(AJUDA.paginas);
    form.moveItem(paginas.getIndex(), achar(ONDE_TITULO).getIndex() + 1);
  }
  Logger.log('Formulário ajustado.');
}

const CURADORIA = ['Situação', 'Chave no Zotero', 'Data da decisão', 'Observação da curadoria'];
const SITUACOES = ['Incluída', 'Pendente', 'Recusada'];

/**
 * Acrescenta à direita da aba de respostas as colunas de registro da curadoria, com lista
 * suspensa na Situação e formato de data. Pode rodar mais de uma vez: só cria o que falta.
 */
function adicionarColunasCuradoria() {
  const form = FormApp.openById(FORM_ID);
  const planilha = SpreadsheetApp.openById(PLANILHA_ID);
  const aba = planilha.getSheets().find(s => s.getFormUrl() && s.getFormUrl().indexOf(form.getId()) >= 0)
    || planilha.getSheets()[0];
  const cab = aba.getRange(1, 1, 1, aba.getLastColumn()).getValues()[0];
  CURADORIA.filter(t => cab.indexOf(t) < 0).forEach(t => {
    aba.getRange(1, aba.getLastColumn() + 1).setValue(t).setFontWeight('bold');
  });
  const col = t => aba.getRange(1, 1, 1, aba.getLastColumn()).getValues()[0].indexOf(t) + 1;
  const linhas = aba.getMaxRows() - 1;
  aba.getRange(2, col('Situação'), linhas).setDataValidation(
    SpreadsheetApp.newDataValidation().requireValueInList(SITUACOES, true).setAllowInvalid(false).build());
  aba.getRange(2, col('Data da decisão'), linhas).setNumberFormat('dd/mm/yyyy');
  Logger.log('Colunas de curadoria na aba "' + aba.getName() + '".');
}

/** Aplica o nome atual ao formulário e à planilha já existentes (os links não mudam). */
function atualizarNome() {
  const form = FormApp.openById(FORM_ID);
  form.setTitle(FORM_TITULO).setDescription(FORM_DESCRICAO).setConfirmationMessage(FORM_CONFIRMACAO);
  const troca = t => String(t || '').replace(/Acervo ANTC/g, 'Portfólio de Publicações')
    .replace(/\bAcervo\b/g, 'Portfólio').replace(/\bacervo\b/g, 'portfólio');
  form.getItems().forEach(item => {
    if (troca(item.getTitle()) !== item.getTitle()) item.setTitle(troca(item.getTitle()));
    if (troca(item.getHelpText()) !== item.getHelpText()) item.setHelpText(troca(item.getHelpText()));
    const tipo = item.getType();
    const comOpcoes = tipo === FormApp.ItemType.CHECKBOX ? item.asCheckboxItem()
      : tipo === FormApp.ItemType.MULTIPLE_CHOICE ? item.asMultipleChoiceItem()
      : tipo === FormApp.ItemType.LIST ? item.asListItem() : null;
    if (!comOpcoes) return;
    const antes = comOpcoes.getChoices().map(c => c.getValue());
    const depois = antes.map(troca);
    if (depois.join('\n') !== antes.join('\n')) comOpcoes.setChoiceValues(depois);
  });
  SpreadsheetApp.openById(PLANILHA_ID).rename(PLANILHA_NOME);
  Logger.log('Formulário e planilha renomeados.');
}
