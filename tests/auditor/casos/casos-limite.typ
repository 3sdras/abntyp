// Documento de casos-limite do auditor (ver tests/auditor/README.md).
// Parâmetros por --input: frente-verso (true/false), paginacao (auto/todas),
// pagina-inicial (inteiro). Os textos "MARCA-..." são localizados por rodar_casos.py:
// não os altere sem ajustar o script.
#import "/lib.typ": *

#let entrada(k, padrao) = sys.inputs.at(k, default: padrao)
#let fv = entrada("frente-verso", "false") == "true"
#let pag = entrada("paginacao", "auto")
#let ini = int(entrada("pagina-inicial", "1"))

#show: dados.with(
  titulo: "Casos-limite do auditor",
  autor: "Ana Auditora",
  instituicao: "Universidade Exemplo",
  local: "Jataí",
  ano: 2026,
  natureza: "MARCA-ROSTO Documento de teste para auditoria",
  objetivo: "como verificação automática.",
  area: "Normalização",
  orientador: "Prof. Dr. João Souza",
  palavras-chave: ("ABNT", "Typst"),
  palavras-chave-en: ("ABNT", "Typst"),
)
#show: normas-abnt.with(fonte: "Times New Roman", frente-verso: fv, paginacao: pag, pagina-inicial: ini)

#let figura(rotulo, largura, altura: 1.5cm, ..args) = container(
  titulo: [#rotulo: título longo o bastante para quebrar em mais de uma linha quando a ilustração é estreita],
  fonte: [Elaborado pela auditora (2026).],
  nota: [Nota da ilustração #rotulo.],
  ..args,
)[#rect(width: largura, height: altura, fill: luma(200))]

#capa()
#folha-rosto()
#sumario()

= INTRODUÇÃO

MARCA-PAR #lorem(110)#footnote[MARCA-NOTA #lorem(45)]

#figura("MARCA-FIG-50", 50%)
#lorem(30)

#figura("MARCA-FIG-80", 80%)
#lorem(30)

#figura("MARCA-FIG-100", 100%)
#lorem(30)

#figura("MARCA-FIG-8CM", 8cm)

#figura("MARCA-TOPO", 60%, altura: 3cm, posicao: "topo")
#lorem(160)

#container(tipo: "tabela", titulo: [MARCA-TAB tabela que ocupa várias páginas], fonte: [Elaborado pela auditora (2026).])[
  #tabela(
    columns: 3,
    table.header([*N*], [*Quadrado*], [*Descrição*]),
    ..range(1, 80).map(i => ([#i], [#(i * i)], [linha #i da tabela longa])).flatten(),
  )
]

= SEGUNDA SEÇÃO

#lorem(330)

#figura("MARCA-FIM", 70%, altura: 4cm)

#lorem(60)
