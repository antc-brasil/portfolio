# Portfólio de Publicações dos Auditores de Controle Externo

Catálogo público da produção bibliográfica de Auditores de Controle Externo, mantido pela ANTC
(antes chamado Acervo ANTC), publicado em **https://portfolio.antcbrasil.org.br/**
(o endereço antigo, acervo.antcbrasil.org.br, foi desativado sem redirecionamento).

- **Base de dados:** grupo público do Zotero [acervo_antc](https://www.zotero.org/groups/6584175) (id 6584175).
  A curadoria é feita só no Zotero; a página lê os dados de lá.
- **Página:** `modelo.html` → `gerar_pagina.py` → `index.html` (arquivo único, sem servidor).
- **Hospedagem:** GitHub Pages. O workflow `.github/workflows/publicar.yml` gera e publica a página
  a cada push, sob demanda e em horário agendado.
- **Google Apps Script** (conta Google da ANTC):
  - `formulario_indicacao.gs`: formulário "Indicar material para o portfólio" (projeto na conta portfolio@).
    `ajustarFormulario` aplica os textos e a validação de dez/2026 ao formulário no ar;
    `adicionarColunasCuradoria` cria na planilha de respostas as colunas Situação (Incluída,
    Pendente, Recusada), Chave no Zotero, Data da decisão e Observação da curadoria, onde cada
    indicação analisada deve ser registrada.
  - `curadoria_api.gs` (mesmo projeto do formulário): app da Web com chave secreta que lê as indicações
    pendentes, registra decisões na planilha e cria rascunhos de e-mail em portfolio@. Implantado em
    dez/2026 ("API da curadoria (rotina diária)").
- **Curadoria automática (na nuvem):** tarefa agendada do Claude Code na nuvem, todo dia às 8h de Brasília
  (`0 11 * * *` UTC), que clona este repositório (`antc-brasil/portfolio`) e segue a skill `.claude/skills/curadoria-portfolio/SKILL.md`
  com o cliente `curadoria_cliente.py` (verificar, pendentes, registrar, rascunho, duplicatas, criar, modelo).
  Roda no ambiente "Curadoria Portfólio" (rede completa; variáveis `CURADORIA_URL`, `CURADORIA_CHAVE` e
  `ZOTERO_CHAVE`), sem conectores. Inclui sozinho só o que confirma numa fonte externa; e-mails ficam como
  rascunho em portfolio@. Nada de segredo neste repositório. Para rodar no Mac, as mesmas chaves podem ficar em
  `~/.config/antc/curadoria.json`. A chave do Zotero é privada, com escrita só no grupo 6584175; a da API da
  curadoria troca-se com `gerarChaveCuradoria` (e então atualizar o ambiente).
  - `assinatura_novidades.gs`: inscrição para avisos por e-mail, resumo semanal e feed RSS.

## Gerar localmente

```bash
python3 gerar_pagina.py            # gera portfolio.html
python3 gerar_previa.py portfolio.html /tmp/portfolio-previa.html   # versão para o Artifact de prévia
```

## Implantação (uma única vez)

1. **GitHub:** criar a organização da ANTC (`antc-brasil`) com o e-mail institucional e,
   dentro dela, o repositório público `acervo` com o conteúdo desta pasta (renomeado para
   `portfolio` em 05/12/2026; o GitHub redireciona o nome antigo).
2. **Pages:** em *Settings → Pages*, origem **GitHub Actions**. Em *Custom domain*,
   `acervo.antcbrasil.org.br`; depois que o certificado sair, marcar **Enforce HTTPS**.
3. **Verificar o domínio** na organização (*Settings → Pages → Add a domain*), para que
   nenhum outro repositório possa usar o subdomínio. O GitHub informa um registro TXT.
4. **DNS de antcbrasil.org.br** (pedido à Trídia ou a quem administra a zona):

   | Tipo  | Nome                                             | Valor                            |
   |-------|--------------------------------------------------|----------------------------------|
   | CNAME | `acervo`                                         | `antc-brasil.github.io.`         |
   | TXT   | `_github-pages-challenge-antc-brasil.acervo`     | `162f2c28c1d40d3f1939cea79ce12d` |

   Com os registros no ar, clicar em **Verify** na verificação do domínio e só então
   preencher o *Custom domain* do passo 2 (antes disso, o endereço provisório
   https://antc-brasil.github.io/acervo/ deixaria de abrir).
5. **Site da ANTC:** botão, guia ou banner "Acervo ANTC" com link para
   `https://acervo.antcbrasil.org.br/`.
6. **Apps Script:** trocar a constante `PAGINA` de `assinatura_novidades.gs` pelo endereço oficial
   e publicar nova versão do app da Web.

Situação em 14/10/2026: DNS criado pela Trídia, domínio verificado, *Custom domain* e HTTPS ativos,
`PAGINA` trocada (app da Web versão 4). Falta só o botão no site da ANTC (passo 5).

## Troca de nome para Portfólio de Publicações (nov/2026)

Novo endereço `portfolio.antcbrasil.org.br`, já cadastrado para verificação na organização antc-brasil.
Registros pedidos à Trídia:

| Tipo  | Nome                                             | Valor                            |
|-------|--------------------------------------------------|----------------------------------|
| CNAME | `portfolio`                                      | `antc-brasil.github.io.`         |
| TXT   | `_github-pages-challenge-antc-brasil.portfolio`  | `2ad31b033aefbed182e999f39cfc04` |

Na virada: Verify → trocar o *Custom domain* para portfolio → Enforce HTTPS → colar os `.gs` novos
no Apps Script (nova versão do app da Web) e renomear os formulários → Trídia cria o redirecionamento
301 de `acervo.antcbrasil.org.br` para `portfolio.antcbrasil.org.br` na Cloudflare e troca o botão do site.

Situação em 24/11/2026: registros criados pela Trídia, domínio portfolio verificado, *Custom domain*
trocado para portfolio, `PAGINA` atualizada (app da Web versão 6) e URL do grupo no Zotero trocada.
Conta acervo@ renomeada para portfolio@; em 28/11, remetente portfolio@ e app da Web versão 7 implantada
por portfolio@ (gatilhos da conta seguem ativos, sem erros). Menu do site da ANTC
aponta para portfolio. Decidido não redirecionar acervo.antcbrasil.org.br (responde 404); o domínio
acervo segue verificado na organização do GitHub, o que impede outro repositório de usá-lo enquanto o
registro CNAME `acervo` existir.

## Publicação a partir do repositório de origem

Esta pasta vive em `antc-repositorio/` de outro repositório e é publicada como raiz de
`antc-brasil/portfolio` (chamado `acervo` até 05/12/2026):

```bash
git subtree split --prefix=antc-repositorio -b acervo-pages
git push git@github.com:antc-brasil/portfolio.git acervo-pages:main   # com a deploy key do repositório
```
