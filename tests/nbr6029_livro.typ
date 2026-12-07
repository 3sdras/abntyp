#import "/lib.typ": *

#show: livro.with(
  titulo: "Manual de Conformidade",
  subtitulo: "Edição de Auditoria",
  autor: "Ana Auditora (org.)",
  editora: "Editora Técnica",
  local: "Brasília",
  ano: 2026,
  edicao: 2,
  volume: 1,
  isbn: "978-65-00000-00-9",
  cabecalho: (par: [Manual de Conformidade], impar: auto),
  reiniciar-notas: true,
)

#book-cover()

#half-title-page(serie: [Série Normas Brasileiras, v. 1])

#book-title-page(
  colaboradores: [Revisão técnica: João Revisor],
)

#book-title-page-verso(
  ano-copyright: 2026,
  detentor-copyright: "Ana Auditora",
  direitos-reproducao: [Todos os direitos reservados.],
  titulo-original: "Compliance Manual",
  ficha-catalografica: [
    Auditora, Ana. Manual de conformidade. Brasília: Editora Técnica, 2026.
  ],
  bibliotecario: "Maria Costa – CRB-1/1234",
  dados-editora: [Editora Técnica Ltda. — Brasília/DF],
)

#book-errata(
  referencia: [AUDITORA, Ana (org.). *Manual de conformidade*. 2. ed. Brasília: Editora Técnica, 2026.],
  itens: (
    (pagina: 14, linha: 3, errado: "errro", correto: "erro"),
  ),
)

#book-dedication[Aos leitores atentos.]

#book-acknowledgments[
  Agradecemos a todos os colaboradores desta edição.
]

#book-epigraph(
  "A clareza é a cortesia do autor.",
  [ORTEGA Y GASSET, José. *Obras completas*. Madri: Alianza, 1983.],
)

#book-list-illustrations()
#book-list-tables()
#book-list-abbreviations((
  "ABNT": "Associação Brasileira de Normas Técnicas",
  "ISBN": "International Standard Book Number",
))
#book-list-symbols((
  ($lambda$, "Comprimento de onda"),
))

#book-toc()

#book-preface[
  Este prefácio apresenta os objetivos da segunda edição.
]

= Fundamentos

Texto inicial do primeiro capítulo com nota de rodapé#footnote[Nota do primeiro capítulo.] e referência à equação @eq-pit.

$ a^2 + b^2 = c^2 $ <eq-pit>

#figure(
  rect(width: 6cm, height: 2cm, stroke: 0.5pt)[Ilustração],
  caption: [Esquema demonstrativo],
)

#figure(
  table(
    columns: 2,
    [Item], [Valor],
    [A], [10],
  ),
  caption: [Tabela demonstrativa],
)

#pagebreak()
Continuação do primeiro capítulo na segunda página do capítulo.

#pagebreak()
Continuação do primeiro capítulo na terceira página do capítulo.

= Desenvolvimento

Texto do segundo capítulo com nota reiniciada#footnote[Primeira nota do segundo capítulo.].

#book-postface[
  Considerações posteriores à conclusão do texto.
]

#book-glossary((
  "Zênite": "Ponto mais alto.",
  "Ápice": "Extremidade superior.",
))

#book-appendix(letra: "A", titulo: "Dados Complementares", rotulo: "ap-a")[
  Conteúdo do apêndice A.
]

#book-appendix(letra: none, titulo: "Apêndice Único")[
  Conteúdo do apêndice único.
]

#book-annex(letra: "A", titulo: "Documento Externo", rotulo: "an-a")[
  Conteúdo do anexo A.
]

#book-annex(letra: none, titulo: "Anexo Único")[
  Conteúdo do anexo único.
]

#book-index((
  ("Conformidade", "15"),
  ("Auditoria", "15"),
))

#book-colophon[
  Composto em Times New Roman e impresso em Brasília, 2026.
]

#book-back-cover(
  resumo: [Resumo da obra na quarta capa.],
)
