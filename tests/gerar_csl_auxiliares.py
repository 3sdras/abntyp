#!/usr/bin/env python3
"""Gera os 3 arquivos CSL auxiliares em src/references/ a partir de abnt.csl.

Uso:
  python3 tests/gerar_csl_auxiliares.py           # gera/atualiza os arquivos
  python3 tests/gerar_csl_auxiliares.py --check   # falha se estiverem dessincronizados
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_DIR = os.path.join(ROOT, "src", "references")
BASE_CSL = os.path.join(REF_DIR, "abnt.csl")

AUTHOR_SHORT_OLD = """  <macro name="author-short">
    <names variable="author">
      <name form="short" font-variant="normal" font-weight="normal" delimiter="; " delimiter-precedes-et-al="never" delimiter-precedes-last="never" et-al-min="4" et-al-use-first="1" initialize-with=". " name-as-sort-order="all">
        <name-part name="family" text-case="capitalize-first" font-style="normal"/>
      </name>"""

AUTHOR_FRASE_NEW = """  <macro name="author-short">
    <names variable="author">
      <name form="short" font-variant="normal" font-weight="normal" and="text" delimiter=", " delimiter-precedes-et-al="never" delimiter-precedes-last="never" et-al-min="4" et-al-use-first="1" initialize-with=". ">
        <name-part name="family" text-case="capitalize-first" font-style="normal"/>
      </name>"""

CITATION_LAYOUT_OLD = """    <layout prefix="(" suffix=")" delimiter="; ">
      <group delimiter=", ">
        <text macro="author-short"/>
        <text macro="issued-year"/>
        <text macro="citation-locator"/>
      </group>
    </layout>"""

CITATION_FRASE_NEW = """    <layout delimiter="; ">
      <text macro="author-short"/>
      <group prefix=" (" suffix=")" vertical-align="sup">
        <group delimiter=", ">
          <text macro="issued-year"/>
          <text macro="citation-locator"/>
        </group>
      </group>
    </layout>"""

CITATION_SEM_PAR_NEW = """    <layout delimiter="; ">
      <group delimiter=", ">
        <text macro="author-short"/>
        <text macro="issued-year"/>
        <text macro="citation-locator"/>
      </group>
    </layout>"""

CITATION_ANO_NEW = """    <layout delimiter=", ">
      <text macro="author-short" text-decoration="underline"/>
      <group delimiter=", ">
        <text macro="issued-year"/>
        <text macro="citation-locator"/>
      </group>
    </layout>"""

def build_aux(base_text):
    assert AUTHOR_SHORT_OLD in base_text, "Bloco author-short não encontrado em abnt.csl"
    assert CITATION_LAYOUT_OLD in base_text, "Bloco citation layout não encontrado em abnt.csl"

    frase = base_text.replace(AUTHOR_SHORT_OLD, AUTHOR_FRASE_NEW, 1).replace(
        CITATION_LAYOUT_OLD, CITATION_FRASE_NEW, 1
    )
    sem_par = base_text.replace(CITATION_LAYOUT_OLD, CITATION_SEM_PAR_NEW, 1)
    ano = base_text.replace(CITATION_LAYOUT_OLD, CITATION_ANO_NEW, 1)

    return {
        "abnt-frase.csl": frase,
        "abnt-sem-par.csl": sem_par,
        "abnt-ano.csl": ano,
    }

def main():
    check = "--check" in sys.argv
    with open(BASE_CSL, "r", encoding="utf-8") as f:
        base_text = f.read()

    outputs = build_aux(base_text)
    stale = []
    for fname, content in outputs.items():
        path = os.path.join(REF_DIR, fname)
        if check:
            if not os.path.exists(path):
                stale.append(fname)
            else:
                with open(path, "r", encoding="utf-8") as f:
                    if f.read() != content:
                        stale.append(fname)
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"Gerado: src/references/{fname}")

    if check and stale:
        raise SystemExit(
            "CSL auxiliares dessincronizados: " + ", ".join(stale)
            + ". Rode: python3 tests/gerar_csl_auxiliares.py"
        )

if __name__ == "__main__":
    main()
