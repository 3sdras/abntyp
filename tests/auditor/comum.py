"""Funções compartilhadas pelos scripts do kit do auditor (tests/auditor/).

Convenções de medida (calibradas nas auditorias da NBR 14724 e da 10520):
- `fundo` é o `bottom` do pdfplumber = linha de base + descendente (~2,6 pt em
  12 pt). Entre linhas do MESMO tamanho, a diferença de `fundo` é exata.
- Δ/t = Δ dividido pelo tamanho da fonte: 1,150 = espaço simples;
  1,725 = 1,5; 3,450 = uma linha de 1,5 em branco (12 pt: 13,8 / 20,7 / 41,4 pt).
"""
import os
import re
import subprocess
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parent.parent
CACHE = Path(os.environ.get("ABNTYP_AUDITOR_CACHE", Path.home() / ".cache" / "abntyp-auditor"))
SAIDA = CACHE / "saida"
PT_CM = 2.54 / 72.0

SIMPLES, UM_E_MEIO = 1.15, 1.725


def cm(pt):
    return pt * PT_CM


def _chave_versao(p):
    return tuple(int(x) for x in re.findall(r"\d+", p.name))


def typst_instalados():
    """Binários baixados por preparar.sh, do mais novo para o mais antigo."""
    return sorted((CACHE / "bin").glob("typst-*"), key=_chave_versao, reverse=True)


def typst_padrao():
    if os.environ.get("ABNTYP_TYPST"):
        return os.environ["ABNTYP_TYPST"]
    link = CACHE / "bin" / "typst"
    return str(link) if link.exists() else "typst"


def versao(binario):
    out = subprocess.run([binario, "--version"], capture_output=True, text=True).stdout
    m = re.search(r"\d+\.\d+\.\d+", out)
    return m.group(0) if m else "?"


def compilar(fonte, pdf, typst=None, raiz=REPO, entradas=None):
    """Compila e separa avisos de fonte ausente (esperados na VM) dos demais.

    Retorna dict(ok, erro, avisos: [bloco], avisos_fonte: int, fontes_ausentes: [nome]).
    ("times" ausente é esperado: só um nome reserva na lista de fontes do pacote.)
    """
    cmd = [typst or typst_padrao(), "compile", "--root", str(raiz)]
    if (CACHE / "fontes").is_dir():
        cmd += ["--font-path", str(CACHE / "fontes")]  # Times New Roman/Arial (ver fontes.py)
    for k, v in (entradas or {}).items():
        cmd += ["--input", f"{k}={v}"]
    cmd += [str(fonte), str(pdf)]
    Path(pdf).parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    blocos = [b.strip() for b in re.split(r"\n(?=(?:warning|error):)", r.stderr) if b.strip()]
    fonte_ausente = [b for b in blocos if b.startswith("warning:") and "font family" in b.split("\n")[0]]
    outros = [b for b in blocos if b not in fonte_ausente]
    return {
        "ok": r.returncode == 0,
        "erro": "\n".join(b for b in outros if b.startswith("error:")),
        "avisos": [b for b in outros if b.startswith("warning:")],
        "avisos_fonte": len(fonte_ausente),
        "fontes_ausentes": sorted({b.split("\n")[0].split(":")[-1].strip() for b in fonte_ausente}),
    }


def faixa_paginas(spec, total):
    """'1,3-5' -> {1,3,4,5} (1-based). None -> todas."""
    if not spec:
        return set(range(1, total + 1))
    pags = set()
    for parte in spec.split(","):
        a, _, b = parte.partition("-")
        pags.update(range(int(a), int(b or a) + 1))
    return {p for p in pags if 1 <= p <= total}


def linhas_pagina(pagina):
    """Agrupa as palavras de uma página em linhas visuais.

    Palavras cujo intervalo vertical se sobrepõe ao da linha (por exemplo,
    sobrescritos) entram na mesma linha. O `fundo` e o `tam` da linha vêm da
    palavra de maior corpo. Colunas lado a lado viram uma linha só (x0..x1).
    """
    palavras = pagina.extract_words(extra_attrs=["size", "fontname"], x_tolerance=1.5)
    palavras.sort(key=lambda w: (w["bottom"], w["x0"]))
    grupos = []
    for w in palavras:
        g = grupos[-1] if grupos else None
        if g:
            sobre = min(g["bottom"], w["bottom"]) - max(g["top"], w["top"])
            altura = min(g["bottom"] - g["top"], w["bottom"] - w["top"])
            if altura > 0 and sobre >= 0.5 * altura:
                g["ws"].append(w)
                g["top"], g["bottom"] = min(g["top"], w["top"]), max(g["bottom"], w["bottom"])
                continue
        grupos.append({"ws": [w], "top": w["top"], "bottom": w["bottom"]})
    linhas = []
    for g in grupos:
        ws = sorted(g["ws"], key=lambda w: w["x0"])
        maior = max(ws, key=lambda w: w["size"])
        linhas.append({
            "top": min(w["top"] for w in ws),
            "fundo": maior["bottom"],
            "x0": ws[0]["x0"],
            "x1": ws[-1]["x1"],
            "tam": round(maior["size"], 2),
            "fonte": maior["fontname"].split("+")[-1],
            "texto": " ".join(w["text"] for w in ws),
        })
    for a, b in zip(linhas, linhas[1:]):
        b["delta"] = b["fundo"] - a["fundo"]
    if linhas:
        linhas[0]["delta"] = None
    return linhas


def pdf_de(arquivo, typst=None, entradas=None, quieto=False):
    """Aceita .pdf (usa como está) ou .typ (compila em SAIDA/<nome>.pdf)."""
    arquivo = Path(arquivo).resolve()
    if arquivo.suffix == ".pdf":
        return arquivo
    pdf = SAIDA / (arquivo.stem + ".pdf")
    r = compilar(arquivo, pdf, typst=typst, entradas=entradas)
    if not quieto:
        status = "ok" if r["ok"] else "FALHOU"
        print(f"[compilação {status} | typst {versao(typst or typst_padrao())} | "
              f"{len(r['avisos'])} aviso(s); fonte ausente: {', '.join(r['fontes_ausentes']) or 'nenhuma'}] {pdf}")
        for b in r["avisos"] + ([r["erro"]] if r["erro"] else []):
            print("  " + b.replace("\n", "\n  "))
    if not r["ok"]:
        raise SystemExit(1)
    return pdf


# ---------------------------------------------------------------------------
# Texto com estilo (referências: itálico de expressões latinas, negrito do título)

def estilo(c):
    """'I', 'B', 'IB' ou '' conforme o nome da fonte do caractere."""
    f = c["fontname"]
    return ("I" if ("Italic" in f or "Oblique" in f) else "") + ("B" if "Bold" in f else "")


def linhas_chars(pagina):
    """Linhas como (texto, chars, mapa). O texto preserva os espaços do PDF, então
    espaço duplo aparece como tal. mapa[i] = índice em chars do i-ésimo caractere do texto."""
    grupos = {}
    for c in pagina.chars:
        grupos.setdefault(round(c["bottom"]), []).append(c)
    out = []
    for _, cs in sorted(grupos.items()):
        cs.sort(key=lambda c: c["x0"])
        texto, mapa = "", []
        for i, c in enumerate(cs):
            texto += c["text"]
            mapa += [i] * len(c["text"])
        out.append((texto, cs, mapa))
    return out


def marcar_estilo(cs):
    """'«I:et al.»' para trechos em itálico, '«B:...»' em negrito, '«IB:...»' nos dois."""
    out, atual = "", ""
    for c in cs:
        e = estilo(c)
        if e != atual:
            if atual:
                out += "»"
            if e:
                out += f"«{e}:"
            atual = e
        out += c["text"]
    return out + ("»" if atual else "")
