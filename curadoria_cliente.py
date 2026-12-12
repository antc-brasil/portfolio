#!/usr/bin/env python3
"""Cliente da API da curadoria do Portfólio (curadoria_api.gs), usado pela skill curadoria-portfolio.

A URL do app da Web, a chave secreta e a chave da API web do Zotero vêm de variáveis de ambiente
(CURADORIA_URL, CURADORIA_CHAVE, ZOTERO_CHAVE — é assim na nuvem) ou, na falta delas, do arquivo local
~/.config/antc/curadoria.json (nunca do repositório):
    {"url": "https://script.google.com/macros/s/.../exec", "chave": "...", "zotero_chave": "..."}
Com "zotero_chave" (criada em zotero.org/settings/keys: leitura da biblioteca pessoal, escrita no grupo 6584175),
tudo passa por api.zotero.org e o Zotero não precisa estar aberto. Sem ela, usa a API local (só leitura).

Uso:
    python3 curadoria_cliente.py verificar                 # pré-requisitos: arquivo local, API, Zotero
    python3 curadoria_cliente.py pendentes [--com-pendentes]
    python3 curadoria_cliente.py registrar LINHA SITUACAO [--chave-zotero K] [--obs TEXTO] [--sobrescrever]
    python3 curadoria_cliente.py rascunho PARA ASSUNTO ARQUIVO_DO_CORPO
    python3 curadoria_cliente.py duplicatas "TÍTULO"       # títulos parecidos no grupo e na biblioteca pessoal
    python3 curadoria_cliente.py criar ITEM.json           # cria item no grupo (JSON no formato da API do Zotero)
    python3 curadoria_cliente.py modelo TIPO               # campos vazios de um tipo (journalArticle, book...)
    python3 curadoria_cliente.py metadados URL             # metas citation_*/DC.* da página do artigo

Saída sempre em JSON na saída padrão.
"""

import argparse
import difflib
import json
import os
import re
import secrets
import ssl
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional

CONFIG = Path.home() / ".config" / "antc" / "curadoria.json"
ZOTERO = "http://127.0.0.1:23119"
ZOTERO_WEB = "https://api.zotero.org"
GRUPO = 6584175
_usuario = None


ENV = {"url": "CURADORIA_URL", "chave": "CURADORIA_CHAVE", "zotero_chave": "ZOTERO_CHAVE"}
_cfg = None


def config() -> dict:
    """Variáveis de ambiente têm precedência; o arquivo local completa o que faltar."""
    global _cfg
    if _cfg is None:
        _cfg = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
        _cfg.update({k: os.environ[v].strip() for k, v in ENV.items() if os.environ.get(v, "").strip()})
    return _cfg


def faltando() -> list:
    return [f"{ENV[k]} (ou \"{k}\" em {CONFIG})" for k in ("url", "chave") if not config().get(k)]


def chamar(acao: str, **dados) -> dict:
    if faltando():
        sys.exit(json.dumps({"ok": False, "erro": "falta " + ", ".join(faltando())}, ensure_ascii=False))
    cfg = config()
    corpo = json.dumps({"chave": cfg["chave"], "acao": acao, **dados}).encode()
    req = urllib.request.Request(cfg["url"], data=corpo, headers={"Content-Type": "application/json"})
    # O Apps Script responde com redirecionamento 302 para o resultado; urllib segue como GET, que é o esperado
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def zotero_web() -> Optional[str]:
    return config().get("zotero_chave") or None


def zotero_get(caminho: str):
    """GET na API do Zotero: web (com zotero_chave) ou local. `caminho` usa a forma local
    (/api/groups/... ou /api/users/0/...); na web, users/0 vira o id do dono da chave."""
    k = zotero_web()
    if k:
        caminho = caminho.replace("/api/users/0", f"/users/{usuario_web()}").replace("/api/", "/")
        req = urllib.request.Request(ZOTERO_WEB + caminho, headers={"Zotero-API-Key": k, "Zotero-API-Version": "3"})
    else:
        req = urllib.request.Request(ZOTERO + caminho, headers={"Zotero-Allowed-Request": "1"})
    return _abrir_zotero(req, 30)


def _abrir_zotero(req: urllib.request.Request, timeout: int):
    """Abre uma requisição ao Zotero e devolve o JSON. Se o Zotero recusar por excesso (429) ou
    estiver sobrecarregado (503), espera o tempo que ele pede em Retry-After (até 60 s) e tenta de
    novo, no máximo 4 vezes. Se a resposta trouxer Backoff, espera esse tempo antes de seguir,
    para a próxima requisição não ser recusada. POST com Zotero-Write-Token pode ser repetido sem
    risco de criar item em dobro: o Zotero ignora o mesmo token na segunda vez."""
    for tentativa in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                dados = json.load(r)
                espera = r.headers.get("Backoff")
            if espera:
                time.sleep(min(float(espera), 60))
            return dados
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or tentativa == 3:
                raise
            pedido = e.headers.get("Retry-After") or e.headers.get("Backoff")
            try:
                espera = float(pedido)
            except (TypeError, ValueError):
                espera = 5 * 2 ** tentativa  # sem indicação: 5, 10, 20 s
            time.sleep(min(espera, 60))


def usuario_web() -> int:
    global _usuario
    if _usuario is None:
        req = urllib.request.Request(f"{ZOTERO_WEB}/keys/current", headers={"Zotero-API-Key": zotero_web()})
        _usuario = _abrir_zotero(req, 30)["userID"]
    return _usuario


def criar(item: dict) -> dict:
    """Cria um item no grupo pela API web. Devolve a chave do item ou o erro do Zotero."""
    k = zotero_web()
    if not k:
        return {"ok": False, "erro": f"falta ZOTERO_CHAVE (ou zotero_chave em {CONFIG})"}
    req = urllib.request.Request(
        f"{ZOTERO_WEB}/groups/{GRUPO}/items", data=json.dumps([item]).encode(), method="POST",
        headers={"Zotero-API-Key": k, "Zotero-API-Version": "3", "Content-Type": "application/json",
                 "Zotero-Write-Token": secrets.token_hex(16)})
    res = _abrir_zotero(req, 60)
    if res.get("successful"):
        return {"ok": True, "chave": res["successful"]["0"]["key"]}
    return {"ok": False, "erro": res.get("failed", res)}


def modelo(tipo: str) -> dict:
    with urllib.request.urlopen(f"{ZOTERO_WEB}/items/new?itemType={urllib.parse.quote(tipo)}", timeout=30) as r:
        return json.load(r)


def normalizar(t: str, inteiro: bool = False) -> str:
    """Título principal (antes dos dois-pontos, salvo inteiro=True), sem acentos nem pontuação, em minúsculas."""
    t = unicodedata.normalize("NFKD", (t if inteiro else t.split(":")[0]).lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", t).split())


def duplicatas(titulo: str) -> dict:
    alvo = normalizar(titulo)
    palavras = [p for p in alvo.split() if len(p) > 4][:4]
    achados = []
    for nome, base in (("grupo", f"/api/groups/{GRUPO}"), ("pessoal", "/api/users/0")):
        vistos = {}
        if nome == "grupo":
            # O grupo é pequeno: ler tudo custa 1 requisição por 100 itens, em vez de uma busca
            # por palavra, e não depende de a busca do Zotero achar a palavra certa.
            inicio = 0
            while True:
                pagina = zotero_get(f"{base}/items/top?limit=100&start={inicio}&format=json")
                for it in pagina:
                    vistos[it["key"]] = it["data"]
                if len(pagina) < 100:
                    break
                inicio += 100
        else:
            for termo in palavras or [alvo]:
                q = urllib.parse.quote(termo)
                for it in zotero_get(f"{base}/items/top?q={q}&qmode=titleCreatorYear&limit=50&format=json"):
                    vistos[it["key"]] = it["data"]
        for chave, d in vistos.items():
            outro = normalizar(d.get("title", ""))
            # Maior entre a semelhança das frases e a parte das palavras do título mais curto
            # presente no outro (pega título abreviado e título sem subtítulo). As palavras vêm do
            # título inteiro e exigem 3 em comum, senão "Licitações sustentáveis: ..." casaria com
            # qualquer título que tenha essas duas palavras.
            a = {w for w in normalizar(titulo, True).split() if len(w) > 3}
            b = {w for w in normalizar(d.get("title", ""), True).split() if len(w) > 3}
            comuns = len(a & b)
            cobertura = comuns / min(len(a), len(b)) if comuns >= 3 else 0
            sim = max(difflib.SequenceMatcher(None, alvo, outro).ratio(), cobertura)
            if sim >= 0.7:
                achados.append({"biblioteca": nome, "chave": chave, "semelhanca": round(sim, 2),
                                "titulo": d.get("title", ""), "tipo": d.get("itemType"), "data": d.get("date", "")})
    achados.sort(key=lambda a: -a["semelhanca"])
    return {"ok": True, "titulo": titulo, "parecidos": achados}


class _Metas(__import__("html.parser").parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.metas = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        nome = a.get("name") or a.get("property") or ""
        if tag == "meta" and re.match(r"(citation_|DC\.|og:)", nome) and a.get("content"):
            self.metas.append((nome, a["content"].strip()))


def _folha_do_servidor(host: str) -> str:
    """Certificado (PEM) que o servidor apresenta pelo mesmo caminho que o urllib usa: pelo proxy HTTPS
    do ambiente, se houver (na nuvem, a conexão direta cai num gateway que intercepta TLS e devolve
    outro certificado, sem AIA). Lido sem verificar, só para achar o endereço do emissor; a verificação
    de verdade acontece depois, no urlopen."""
    import http.client
    sem = ssl._create_unverified_context()
    px = urllib.request.getproxies().get("https")
    if px and not urllib.request.proxy_bypass(host):
        p = urllib.parse.urlparse(px if "://" in px else "http://" + px)
        cab = {}
        if p.username:
            import base64
            cred = f"{urllib.parse.unquote(p.username)}:{urllib.parse.unquote(p.password or '')}"
            cab["Proxy-Authorization"] = "Basic " + base64.b64encode(cred.encode()).decode()
        conn = http.client.HTTPSConnection(p.hostname, p.port or 80, context=sem, timeout=30)
        conn.set_tunnel(host, 443, headers=cab)
    else:
        conn = http.client.HTTPSConnection(host, 443, context=sem, timeout=30)
    try:
        conn.connect()
        return ssl.DER_cert_to_PEM_cert(conn.sock.getpeercert(binary_form=True))
    finally:
        conn.close()


def _contexto_com_intermediario(host: str) -> ssl.SSLContext:
    """Servidores que não enviam o certificado intermediário (ex.: revistacrivo.tcdf.tc.br) falham em
    Linux. Como os navegadores, baixa o intermediário pelo endereço AIA do próprio certificado e valida
    a cadeia normalmente — a verificação continua ligada."""
    folha = _folha_do_servidor(host)
    with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False) as f:
        f.write(folha)
    ctx = ssl.create_default_context()
    # Intermediários carregados no repositório não podem virar âncora: a cadeia tem de terminar numa
    # raiz autoassinada que o sistema já confia (o Python 3.13+ liga PARTIAL_CHAIN por padrão).
    ctx.verify_flags &= ~getattr(ssl, "VERIFY_X509_PARTIAL_CHAIN", 0)
    atual = f.name
    # Segue o AIA em cadeia (folha → YE2 → Root YE assinada por ISRG Root X2 → …): servidores Linux
    # mais antigos não têm as raízes novas da Let's Encrypt, mas têm a X1/X2 que as assinam.
    for _ in range(4):
        emissores = ssl._ssl._test_decode_cert(atual).get("caIssuers") or ()
        if not emissores:
            break
        with urllib.request.urlopen(emissores[0], timeout=30) as r:
            dados = r.read()
        pem = dados.decode() if dados.startswith(b"-----") else ssl.DER_cert_to_PEM_cert(dados)
        with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False) as g:
            g.write(pem)
        info = ssl._ssl._test_decode_cert(g.name)
        if info.get("subject") == info.get("issuer"):
            break  # raiz autoassinada baixada por HTTP: nunca confiar; só as do sistema valem
        ctx.load_verify_locations(cadata=pem)
        atual = g.name
    return ctx


def baixar_pagina(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (curadoria do Portfolio ANTC)"})
    try:
        r = urllib.request.urlopen(req, timeout=40)
    except urllib.error.URLError as e:
        if not isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError):
            raise
        host = urllib.parse.urlparse(url).hostname
        r = urllib.request.urlopen(req, timeout=40, context=_contexto_com_intermediario(host))
    with r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")


def _nome_cert(pem: str) -> dict:
    with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False) as f:
        f.write(pem)
    d = ssl._ssl._test_decode_cert(f.name)
    cn = lambda campo: dict(x[0] for x in d.get(campo, ())).get("commonName")  # noqa: E731
    return {"sujeito": cn("subject"), "emissor": cn("issuer"), "aia": list(d.get("caIssuers") or ())}


def diagnostico_tls(url: str) -> dict:
    """Mostra por que a verificação TLS falha neste ambiente (só leitura; nada de segredo na saída)."""
    host = urllib.parse.urlparse(url).hostname
    out: dict = {"python": sys.version.split()[0], "openssl": ssl.OPENSSL_VERSION,
                 "caminhos": ssl.get_default_verify_paths()._asdict(),
                 "env_certs": {k: os.environ[k] for k in ("SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE",
                                                          "CURL_CA_BUNDLE", "NODE_EXTRA_CA_CERTS") if k in os.environ}}
    proxies = {}
    for k, v in urllib.request.getproxies().items():
        # Listas de exceção (no_proxy, grpc_no_proxy...) não são URL; dos proxies, só servidor:porta
        if "no" in k.split("_") or "," in v:
            proxies[k] = v[:200]
            continue
        try:
            p = urllib.parse.urlparse(v if "://" in v else "http://" + v)
            proxies[k] = f"{p.hostname}:{p.port}"  # sem usuário/senha
        except ValueError:
            proxies[k] = "(não interpretável)"
    out["proxies"] = proxies
    loja = ssl.create_default_context().get_ca_certs()
    out["loja"] = {"total_cafile": len(loja), "isrg": sorted({dict(x[0] for x in c["subject"]).get("commonName", "")
                                                              for c in loja if "ISRG" in str(c["subject"])})}
    try:
        out["direto"] = _nome_cert(ssl.get_server_certificate((host, 443)))
    except Exception as e:  # noqa: BLE001
        out["direto"] = f"{type(e).__name__}: {e}"
    # Certificado que o caminho do urllib (com proxy, se houver) recebe — lido sem verificar, só para inspeção
    try:
        out["via_urllib"] = _nome_cert(_folha_do_servidor(host))
    except Exception as e:  # noqa: BLE001
        out["via_urllib"] = f"{type(e).__name__}: {e}"
    try:
        ctx = _contexto_com_intermediario(host)
        out["cadeia_aia"] = [dict(x[0] for x in c["subject"]).get("commonName") for c in ctx.get_ca_certs()
                             if c not in loja]
        urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}),
                               timeout=40, context=ctx).close()
        out["com_aia"] = "ok"
    except Exception as e:  # noqa: BLE001
        out["com_aia"] = f"{type(e).__name__}: {e}"
    return out


def metadados(url: str) -> dict:
    try:
        pagina = baixar_pagina(url)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "url": url, "erro": f"{type(e).__name__}: {e}"}
    p = _Metas()
    p.feed(pagina)
    campos = {}
    for nome, valor in p.metas:
        if nome != "citation_reference":
            campos.setdefault(nome, []).append(valor)
    return {"ok": True, "url": url, "metas": {k: v[0] if len(v) == 1 else v for k, v in campos.items()}}


def verificar() -> dict:
    problemas = []
    if faltando():
        problemas.append("falta " + ", ".join(faltando()))
    else:
        try:
            r = chamar("pendentes")
            if not r.get("ok"):
                problemas.append("API da curadoria: " + r.get("erro", "erro"))
        except Exception as e:  # noqa: BLE001
            problemas.append(f"API da curadoria inacessível: {e}")
    try:
        zotero_get(f"/api/groups/{GRUPO}/items/top?limit=1&format=json")
    except Exception as e:  # noqa: BLE001
        problemas.append(f"Zotero inacessível ({'API web' if zotero_web() else 'API local; app fechado?'}): {e}")
    if not zotero_web():
        problemas.append("sem ZOTERO_CHAVE: dá para ler, mas não para criar itens")
    else:
        try:
            req = urllib.request.Request(f"{ZOTERO_WEB}/keys/current", headers={"Zotero-API-Key": zotero_web()})
            acesso = json.load(urllib.request.urlopen(req, timeout=30)).get("access", {})
            g = acesso.get("groups", {})
            if not (g.get(str(GRUPO), g.get("all", {})).get("write")):
                problemas.append(f"zotero_chave sem escrita no grupo {GRUPO}")
        except Exception as e:  # noqa: BLE001
            problemas.append(f"zotero_chave inválida: {e}")
    return {"ok": not problemas, "problemas": problemas}


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verificar")
    p = sub.add_parser("pendentes")
    p.add_argument("--com-pendentes", action="store_true")
    r = sub.add_parser("registrar")
    r.add_argument("linha", type=int)
    r.add_argument("situacao", choices=["Incluída", "Pendente", "Recusada"])
    r.add_argument("--chave-zotero", default="")
    r.add_argument("--obs", default="")
    r.add_argument("--sobrescrever", action="store_true")
    m = sub.add_parser("rascunho")
    m.add_argument("para")
    m.add_argument("assunto")
    m.add_argument("arquivo_corpo")
    d = sub.add_parser("duplicatas")
    d.add_argument("titulo")
    c = sub.add_parser("criar")
    c.add_argument("arquivo_item")
    t = sub.add_parser("modelo")
    t.add_argument("tipo")
    u = sub.add_parser("metadados")
    u.add_argument("url")
    g = sub.add_parser("diagnostico-tls")
    g.add_argument("url")
    a = ap.parse_args()

    if a.cmd == "verificar":
        out = verificar()
    elif a.cmd == "pendentes":
        out = chamar("pendentes", incluirPendentes=a.com_pendentes)
    elif a.cmd == "registrar":
        out = chamar("registrar", linha=a.linha, situacao=a.situacao, chaveZotero=a.chave_zotero,
                     observacao=a.obs, sobrescrever=a.sobrescrever)
    elif a.cmd == "rascunho":
        out = chamar("rascunho", para=a.para, assunto=a.assunto, corpo=Path(a.arquivo_corpo).read_text())
    elif a.cmd == "criar":
        out = criar(json.loads(Path(a.arquivo_item).read_text()))
    elif a.cmd == "modelo":
        out = modelo(a.tipo)
    elif a.cmd == "metadados":
        out = metadados(a.url)
    elif a.cmd == "diagnostico-tls":
        out = diagnostico_tls(a.url)
    else:
        out = duplicatas(a.titulo)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
