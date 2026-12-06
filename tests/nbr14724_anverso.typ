#import "/lib.typ": *

#show: dados.with(
  titulo: "Regressão NBR 14724",
  subtitulo: "validação automática de geometria e paginação",
  autor: "Maria da Silva",
  instituicao: "Universidade Exemplo",
  local: "Goiânia",
  ano: 2026,
  natureza: "Dissertação apresentada ao Programa de Pós-Graduação",
  objetivo: "como requisito parcial para obtenção do título de Mestre.",
  area: "Ciência da Computação",
  orientador: "Prof. Dr. João Souza",
  palavras-chave: ("ABNT", "Typst"),
  palavras-chave-en: ("ABNT", "Typst"),
)

#show: normas-abnt.with(fonte: "Times New Roman")

#capa()
#folha-rosto()
#ficha-catalografica[
  #set par(first-line-indent: 0pt, justify: false)
  Silva, Maria da.

  #h(1em) Regressão NBR 14724. Goiânia, 2026.
]
#errata(
  referencia: [SILVA, Maria da. *Regressão NBR 14724*: verificação de referência em espaço simples na errata com quebra de linha. Goiânia, 2026.],
  itens: ((folha: 16, linha: 10, onde-se-le: "auto-clavado", leia-se: "autoclavado"),),
)
#agradecimentos[Texto de agradecimentos.]
#resumo[Resumo de teste em parágrafo único.]
#resumo-en[Abstract in a single paragraph.]
#lista-ilustracoes(tipo: "todas")
#lista-siglas(("ABNT": "Associação Brasileira de Normas Técnicas", "IBGE": "Instituto Brasileiro de Geografia e Estatística"))
#lista-simbolos((([$d_(a b)$], [Distância euclidiana]), ([$O(n)$], [Ordem de um algoritmo])))
#sumario()

= Introdução

Primeiro parágrafo longo para medir margens, recuo da primeira linha, entrelinha e notas de rodapé.#footnote[Primeira nota de rodapé longa o suficiente para quebrar em duas linhas e verificar alinhamento sob a primeira letra e espaçamento simples.] Segundo período.#footnote[Segunda nota de rodapé logo após a primeira para verificar ausência de espaço extra entre notas.]

#citacao-longa("Silva", "2023", "45")[
  Esta é uma citação direta longa com mais de três linhas para medir o recuo de 4 cm da margem esquerda, a fonte de 10 pt e o espaçamento simples entre linhas conforme ABNT NBR 14724:2024.
]

== Subseção de teste

Parágrafo após subseção para medir o vão antes e depois da subseção.

#container(
  titulo: "Figura flutuante no topo",
  fonte: "Elaboração própria.",
  explicacao: "Legenda explicativa entre a fonte e a nota.",
  nota: "Nota explicativa.",
  posicao: "topo",
)[
  #rect(width: 6cm, height: 1.5cm, stroke: 1pt)[6cm]
]

#pagebreak()

= Figuras e larguras

#container(titulo: "Figura 80 por cento", fonte: "Autor.")[
  #rect(width: 80%, height: 1.2cm, stroke: 1pt)[80%]
]

#container(titulo: "Figura 50 por cento", fonte: "Autor.")[
  #rect(width: 50%, height: 1.2cm, stroke: 1pt)[50%]
]

#container(titulo: "Figura 100 por cento", fonte: "Autor.")[
  #rect(width: 100%, height: 1.2cm, stroke: 1pt)[100%]
]

#container(titulo: "Título de quadro estreito de dois centímetros para testar alargamento adaptativo", fonte: "Autor.", tipo: "quadro")[
  #rect(width: 2cm, height: 1.2cm, stroke: 1pt)[2cm]
]

#figure(
  raw("x = 1", block: true),
  caption: [Listagem avulsa com título longo para testar alargamento e travessão],
)

#apendice("A", "Questionário")
Texto do apêndice.
