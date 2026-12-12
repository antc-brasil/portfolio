---
name: curadoria-portfolio
description: Rotina de curadoria do Portfólio de Publicações dos Auditores de Controle Externo (ANTC) — lê as indicações novas do formulário, cataloga no grupo Zotero 6584175 as que forem verificáveis, registra cada decisão na planilha e deixa rascunhos de e-mail em portfolio@ quando faltar informação. Use na tarefa agendada diária ou quando o usuário pedir "rode a curadoria", "catalogue as indicações", "nova rodada do portfólio".
---

# Curadoria do Portfólio de Publicações

Responder e relatar sempre em **português (pt-BR)**.

Pasta de trabalho: a raiz do repositório `antc-brasil/portfolio` (na nuvem) — no Mac do curador, a pasta
`antc-repositorio` do repositório `conectores-mcp`, que é publicada nesse repositório.
Cliente: `python3 -I curadoria_cliente.py <comando>` (saída em JSON). Segredos vêm das variáveis de ambiente
`CURADORIA_URL`, `CURADORIA_CHAVE` e `ZOTERO_CHAVE` (ou, no Mac, de `~/.config/antc/curadoria.json`) —
**nunca** imprimir, copiar para arquivos, commits, relatórios ou e-mails.
Use um diretório temporário (`mktemp -d`) para os JSON de itens e corpos de e-mail; não deixe arquivos
novos no repositório.

## 0. Pré-requisitos

`python3 -I curadoria_cliente.py verificar`. Se `ok` for falso, **não prossiga**: relate os problemas e pare.

## 1. Ler as indicações

`python3 -I curadoria_cliente.py pendentes` → indicações com Situação vazia (com `linha` da planilha).
Se a lista vier vazia: relatório de uma linha ("Nenhuma indicação nova") e fim.
Ler **todas as colunas** de cada indicação (o ISBN ou o DOI às vezes está em "DOI/ISBN", às vezes em
"Observações"). O campo DOI/ISBN costuma trazer o ISSN da revista: confirma a revista, não localiza o artigo.

## 2. Para cada indicação

### 2a. Duplicata
`python3 -I curadoria_cliente.py duplicatas "TÍTULO"`.
- Parecido no **grupo** com semelhança ≥ 0,9 e mesmo tipo/ano → registrar **Recusada**, obs. "Já consta no
  portfólio (CHAVE)". Não mandar e-mail.
- Obras **distintas** não são duplicata, mesmo com título parecido: dissertação/tese × artigo derivado dela,
  capítulo × livro, artigo × outro artigo da mesma pesquisa. Seguir normalmente (2b–2e) e citar na obs.
  "Relacionada a CHAVE".
- Parecido no grupo com semelhança menor, ou dúvida sobre versões **da mesma obra** (1ª × 2ª edição,
  preprint × publicado, tradução) → **Pendente**, obs. "Verificar duplicata com CHAVE". Não decidir sozinho.
- Parecido só na biblioteca **pessoal**: não é duplicata; pode servir de fonte de metadados.
- Se o comando falhar (o cliente já espera e repete sozinho quando o Zotero recusa por excesso, erro 429),
  **não incluir sem a verificação**: registrar **Pendente** com obs. `[técnico] duplicatas: ERRO
  (tentativa N; DD/MM)`, como na seção 3, e seguir para a próxima indicação.

### 2b. Metadados (ordem de preferência)
1. DOI → `curl -sL -H "Accept: application/vnd.citationstyles.csl+json" https://doi.org/DOI`
2. Página do artigo → `python3 -I curadoria_cliente.py metadados URL` (metas `citation_*` / `DC.*` / `og:`;
   revistas OJS quase sempre têm). Use este comando, não `curl`: ele completa a cadeia de certificados de
   servidores que não enviam o intermediário (caso da Revista Crivo do TCDF), coisa que o `curl` na nuvem
   não faz. Títulos OJS às vezes vêm com "::" no lugar de ":" — corrigir para um só dois-pontos.
   INTOSAI Journal: `https://intosaijournal.org/wp-json/wp/v2/search?search=TÍTULO`.
3. Livro com ISBN → página da editora, catálogo de biblioteca (não usar Google Books em lote).

**Proibido nesta rotina:** baixar PDF (precisa de autorização do usuário), consultas em lote ao Google
Scholar, contornar bloqueios anti-robô (ex.: Anubis do repositório FGV). Se o único caminho for um desses,
a indicação fica **Pendente** com obs. explicando o que falta (ex.: "Precisa baixar PDF da edição para
achar páginas").

### 2c. Critério para incluir sozinho
Incluir **só se todos** valerem:
- título, autores, ano e veículo (revista/editora/instituição) **confirmados numa fonte externa** (DOI ou
  página oficial), não apenas na declaração do indicador;
- coluna Auditores no formato "Nome Completo (SIGLA)" por linha — a associação é **confiada à declaração**,
  sem conferir filiação;
- cada auditor declarado aparece entre os autores da fonte (nomes abreviados na fonte são aceitos se
  compatíveis com o nome completo declarado);
- não é duplicata (2a).

Faltou algo que só o indicador pode dar (link, páginas, coautores, ISBN) → **Pendente** + rascunho de e-mail (2f).
A fonte existe mas não abriu por erro técnico (certificado, tempo esgotado, HTTP 5xx, bloqueio de rede) →
**Pendente** com observação começando por `[técnico]` e o erro exato; **sem** e-mail ao indicador (o
problema não é dele). A rotina tenta de novo nas execuções seguintes (seção 3).
Fora do escopo (não é publicação de auditor de controle externo, material sem publicação identificável) →
**Recusada** com obs.; e-mail só se a recusa precisar de explicação ao indicador.

### 2d. Criar o item
`python3 -I curadoria_cliente.py modelo journalArticle` (ou `book`, `bookSection`, `thesis`, `report`,
`conferencePaper`) dá os campos válidos. Preencher num JSON no scratchpad e
`python3 -I curadoria_cliente.py criar ARQUIVO.json` → chave do item.

Convenções do grupo:
- **Autores:** auditores com o **nome completo** declarado (mesmo que a fonte abrevie); demais coautores
  como publicados. Ordem da fonte.
- **Extra:** uma linha por auditor, `Nome Completo (SIGLA)` — só auditores.
- `language`: "pt" (ou a língua do texto). `date`: como na fonte (ano basta).
- Lugar: só a cidade. Editora: sem a palavra "Editora" ("Fórum", não "Editora Fórum").
- Teses: `thesisType` "Dissertação (Mestrado … em …)" / "Tese (Doutorado … em …)".
- `url`: a página do artigo, não o PDF da edição. `DOI`/`ISBN`/`ISSN` quando houver.
- `abstractNote`: só o resumo do autor (sem sinopse de editora; nunca gerar resumo).
- `tags`: **no máximo 3** etiquetas por item, de preferência **já existentes** no grupo
  (`curl -s "https://api.zotero.org/groups/6584175/tags?limit=200"`). Antes de reaproveitar uma existente,
  ver os itens que já a usam (`curl -sG https://api.zotero.org/groups/6584175/items/top --data-urlencode "tag=ETIQUETA" -d limit=20`)
  e só aplicá-la se o item novo se parecer com eles — o nome da etiqueta não basta (ex.: "neoinstitucionalismo"
  ali designa os tribunais de contas como instituição, não a Nova Economia Institucional aplicada ao
  crescimento agrícola). Se nenhuma existente descrever bem o
  tema, pode criar etiqueta nova: curta, em minúsculas, em português, no estilo das existentes e sem repetir
  o sentido de uma que já exista (ex.: não criar "tribunal de contas" se já há "tribunais de contas").
  Citar no relatório final as etiquetas novas criadas.

### 2e. Registrar a decisão
`python3 -I curadoria_cliente.py registrar LINHA Incluída --chave-zotero CHAVE [--obs "..."]`
(ou `Pendente` / `Recusada` com `--obs` explicando). Uma decisão por linha; nunca `--sobrescrever` na rotina.

### 2f. Rascunho de e-mail (só rascunho; quem envia é o usuário)
Escrever o corpo num arquivo e `python3 -I curadoria_cliente.py rascunho EMAIL_DO_INDICADOR "Portfólio de
Publicações – sua indicação" ARQUIVO`. Sai da conta portfolio@. Tom cordial e breve: agradecer a indicação,
citar o título, dizer exatamente o que falta e como responder. Assinar "Curadoria do Portfólio de
Publicações – ANTC". Um rascunho por indicação pendente nova (não repetir para quem já está Pendente).

## 3. Indicações já Pendentes
`pendentes --com-pendentes` também traz as marcadas como Pendente (com `observacaoAnterior`). Na rotina
diária, reprocessar **só** as que têm `observacaoAnterior` começando por `[técnico]`: tentar de novo a fonte
e, se agora der para confirmar, seguir 2c–2e normalmente (registrar sobre Pendente é permitido). As demais
Pendentes ficam como estão. Não criar novo rascunho para nenhuma delas.

Limite de tentativas: se a fonte falhar de novo, registrar Pendente outra vez com a obs. atualizada no
formato `[técnico] ERRO (tentativa N; DD/MM)`, contando as tentativas já anotadas. Na **3ª falha**, trocar o
início da obs. para `[curador]` ("[curador] Fonte inacessível na nuvem após 3 tentativas: ERRO; conferir
de outra rede") — assim a rotina para de tentar — e destacar o caso no relatório final. Erro de conexão
recusada ou reiniciada ("Connection reset", "refused") repetido costuma ser bloqueio da origem da nuvem,
não instabilidade.

## 4. Página
Não precisa regerar: a página no ar consulta o Zotero ao abrir, e o workflow do GitHub regera a cópia
embutida em horário agendado. Não fazer commit nem push na rotina.

## 5. Relatório final (curto, em português)
- Quantas indicações novas; para cada uma: título abreviado → decisão (chave Zotero ou motivo).
- Rascunhos criados em portfolio@ que aguardam envio.
- O que precisa do usuário (PDF a baixar, duplicata a decidir, erro de pré-requisito).
Sem segredos, URLs da API ou chaves no relatório.
