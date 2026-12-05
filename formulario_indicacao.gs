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
  form.addParagraphTextItem().setTitle('Auditor(es) autor(es) e respectivo tribunal de contas').setRequired(true)
    .setHelpText('Um por linha: Nome completo (sigla do tribunal)');
  form.addTextItem().setTitle('DOI ou ISBN (se houver)')
    .setHelpText('Com o DOI/ISBN a curadoria importa os dados da obra automaticamente');
  form.addTextItem().setTitle('Link para a publicação').setRequired(true).setValidation(validaUrl)
    .setHelpText('Página oficial da obra: revista, editora, repositório da universidade ou portal onde foi publicada');
  form.addTextItem().setTitle('Onde foi publicada').setRequired(true)
    .setHelpText('Nome do periódico, da editora, da instituição de ensino ou do portal');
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
