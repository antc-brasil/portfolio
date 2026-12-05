#!/usr/bin/env python3
"""Gera portfolio.html a partir da biblioteca pública do grupo Zotero da ANTC.

A página resultante é um arquivo único (HTML + CSS + JS inline; a fonte Lato do
Google Fonts é opcional e cai para fontes do sistema se bloqueada), publicada no
GitHub Pages em https://portfolio.antcbrasil.org.br/ por .github/workflows/publicar.yml.
Ela traz uma cópia dos dados embutida e, ao abrir, atualiza-se pela API do Zotero;
se a consulta falhar, fica com a cópia.

Uso:
    python3 gerar_pagina.py            # gera portfolio.html ao lado deste script
    python3 gerar_pagina.py saida.html
"""

import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

GROUP_ID = 6584175
# Universidade Federal do Rio Grande do Sul - ABNT (autoria completa)
ESTILO = "associacao-brasileira-de-normas-tecnicas-ufrgs"
# Outros formatos da caixa "Como citar" (estilos CSL do Zotero, em pt-BR)
ESTILOS_EXTRAS = {"APA": "apa", "Chicago": "chicago-author-date", "Harvard": "harvard-cite-them-right",
                  "IEEE": "ieee", "MLA": "modern-language-association", "Vancouver": "vancouver"}

CONFIG = {
    "groupId": GROUP_ID,
    # "auto": usa a cópia embutida e tenta atualizar pela API; "estatico": só a cópia
    "modo": "auto",
    # Tags de controle interno que não devem aparecer como tema
    "tagsIgnoradas": ["lido", "a revisar", "a ler"],
    # Formulário Google de indicação de material (criado por formulario_indicacao.gs):
    # usado pelo botão "Indicar material para o portfólio" e pelo link "Sugira a inclusão" do rodapé
    "linkSugestao": "https://docs.google.com/forms/d/e/1FAIpQLSf0FiBEJYjNNkqbzx_rdU-mSZHbHyH_qsfLBJQ1hIKZXNBizA/viewform",
    "linkIndicacao": "https://docs.google.com/forms/d/e/1FAIpQLSf0FiBEJYjNNkqbzx_rdU-mSZHbHyH_qsfLBJQ1hIKZXNBizA/viewform",
    # Formulário de cadastro para avisos de novos itens por e-mail (criado por assinatura_novidades.gs);
    # vazio: o botão "Receber novidades por e-mail" não aparece
    "linkNovidades": "https://docs.google.com/forms/d/e/1FAIpQLSfLgRp2XqHU-KQyRWUn_qWPHVsooTd79CjO7GlX10EOz6oLWQ/viewform",
    # Feed RSS servido pelo app da Web de assinatura_novidades.gs; vazio: o link "Assinar via RSS" não aparece
    "linkFeed": "https://script.google.com/macros/s/AKfycbwD40aP4oFWycKv4_uPhAHNTUs2RQ1MaS7i5Tb39ho4JJVHRZM-akvmHFhhgFiqSVxQ5Q/exec?feed=rss",
    # Oculta resumos que começam com "[Resumo gerado por IA"
    "ocultarResumosIA": True,
}

API = f"https://api.zotero.org/groups/{GROUP_ID}"
AQUI = Path(__file__).resolve().parent


# Esperas (s) entre tentativas quando a API do Zotero falha de forma passageira
ESPERAS = (10, 30)


def baixar_json(url: str):
    """GET na API com nova tentativa em erro 5xx, 429 ou falha de rede."""
    for espera in (*ESPERAS, None):
        try:
            req = urllib.request.Request(url, headers={"Zotero-API-Version": "3"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r), r.headers
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            passageiro = not isinstance(e, urllib.error.HTTPError) or e.code >= 500 or e.code == 429
            if espera is None or not passageiro:
                raise
            print(f"  API do Zotero falhou ({e}); nova tentativa em {espera}s", file=sys.stderr)
            time.sleep(espera)


def buscar_tudo(caminho: str, extra: str = "") -> list:
    saida = []
    start = 0
    while True:
        lote, cab = baixar_json(f"{API}/{caminho}?format=json&limit=100&start={start}{extra}")
        total = int(cab.get("Total-Results", "0"))
        saida.extend(lote)
        if len(lote) < 100 or len(saida) >= total:
            return saida
        start += 100


def citacoes_extras() -> dict:
    """{chave do item: {formato: bib}} para os formatos além do ABNT.

    Um formato que não vier fica de fora da cópia embutida; a página o busca
    na API quando o visitante o escolher."""
    saida = {}
    for nome, estilo in ESTILOS_EXTRAS.items():
        try:
            itens = buscar_tudo("items/top", f"&include=bib&style={estilo}&locale=pt-BR")
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"  formato {nome} indisponível agora ({e}); segue sem ele", file=sys.stderr)
            continue
        for i in itens:
            saida.setdefault(i["key"], {})[nome] = i.get("bib", "")
    return saida


def enxugar(item: dict) -> dict:
    """Mantém só o que a página usa (notas e anexos já ficam de fora via items/top)."""
    d = item["data"]
    campos = ("itemType", "title", "creators", "tags", "collections", "abstractNote", "DOI", "url", "extra",
              "thesisType", "publicationTitle", "bookTitle", "university", "publisher")
    return {
        "key": item["key"],
        "meta": {"parsedDate": item.get("meta", {}).get("parsedDate", "")},
        "bib": item.get("bib", ""),
        "bibtex": item.get("bibtex", ""),
        "ris": item.get("ris", ""),
        "citacoes": item.get("citacoes", {}),
        "data": {k: d[k] for k in campos if d.get(k)},
    }


def main() -> None:
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "portfolio.html"
    items = buscar_tudo("items/top", f"&include=data,bib,bibtex,ris&style={ESTILO}&locale=pt-BR")
    cols = buscar_tudo("collections")
    extras = citacoes_extras()
    for i in items:
        i["citacoes"] = extras.get(i["key"], {})
    snapshot = {
        "items": [enxugar(i) for i in items if not i["data"].get("deleted")],
        "collections": [{"key": c["key"], "name": c["data"]["name"]}
                        for c in cols if not c["data"].get("deleted")],
        "geradoEm": datetime.now().strftime("%d/%m/%Y"),
    }
    # "</" escapado para o JSON não fechar a tag <script> antes da hora
    js = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    html = (AQUI / "modelo.html").read_text(encoding="utf-8")
    html = html.replace("/*__CONFIG__*/{}", js(CONFIG), 1)
    html = html.replace('/*__SNAPSHOT__*/{"items": [], "collections": [], "geradoEm": ""}', js(snapshot), 1)
    # Descoberta automática do feed pelos leitores de RSS
    if CONFIG.get("linkFeed"):
        html = html.replace("</title>", '</title>\n<link rel="alternate" type="application/rss+xml" '
                            f'title="Portfólio de Publicações — Novidades" href="{CONFIG["linkFeed"]}">', 1)
    destino.write_text(html, encoding="utf-8")
    # Aviso para a curadoria: obras sem Auditor(a) identificado no campo Extra
    padrao = re.compile(r"^[^:()]+?\s*\([^():]+\)$")
    for i in snapshot["items"]:
        linhas = re.split(r"\n|;", i["data"].get("extra", ""))
        if not any(padrao.match(l.strip()) for l in linhas):
            print(f"  sem Auditor(a) no campo Extra: {i['data'].get('title', i['key'])[:70]}")
        if i["data"]["itemType"] == "thesis" and not i["data"].get("thesisType"):
            print(f"  Tese sem o campo Tipo (ex.: Tese (Doutorado em Direito)): {i['data'].get('title', i['key'])[:70]}")
    print(f"{len(snapshot['items'])} itens, {len(snapshot['collections'])} coleções → {destino}")


if __name__ == "__main__":
    main()
