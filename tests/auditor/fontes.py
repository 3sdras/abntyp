#!/usr/bin/env python3
"""Cria cópias das fontes Liberation com o nome de família das fontes da Microsoft.

As Liberation têm a MESMA métrica de Times New Roman e Arial. Renomeadas, os
documentos que pedem "Times New Roman" compilam na VM sem cair na fonte reserva
do Typst (Libertinus), e as medidas valem para o documento real. Os arquivos vão
para o cache do auditor (fora do repositório); compilar() passa --font-path.
"""
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

sys.dont_write_bytecode = True  # não criar __pycache__ na pasta do usuário
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import CACHE  # noqa: E402

PARES = {"Liberation Serif": "Times New Roman", "Liberation Sans": "Arial"}
ESTILOS = {"Regular": "Regular", "Bold": "Bold", "Italic": "Italic", "BoldItalic": "Bold Italic"}
ORIGENS = [Path("/usr/share/fonts/truetype/liberation"), Path("/usr/share/fonts/truetype/liberation2"),
           Path("/Library/Fonts"), Path.home() / "Library" / "Fonts"]


def achar(familia, estilo):
    nome = familia.replace(" ", "") + "-" + estilo + ".ttf"
    for d in ORIGENS:
        if (d / nome).exists():
            return d / nome
    return None


def main():
    destino = CACHE / "fontes"
    destino.mkdir(parents=True, exist_ok=True)
    for origem, alvo in PARES.items():
        feitos = []
        for estilo, sub in ESTILOS.items():
            arq = achar(origem, estilo)
            if not arq:
                continue
            f = TTFont(arq)
            ps = alvo.replace(" ", "") + ("" if estilo == "Regular" else "-" + estilo)
            for rec in f["name"].names:
                if rec.nameID in (1, 16):
                    rec.string = alvo
                elif rec.nameID == 4:
                    rec.string = alvo if estilo == "Regular" else f"{alvo} {sub}"
                elif rec.nameID == 6:
                    rec.string = ps
            f.save(destino / f"{ps}.ttf")
            feitos.append(estilo)
        print(f"{alvo} ← {origem}: {', '.join(feitos) or 'NÃO ENCONTRADA'}")


if __name__ == "__main__":
    main()
