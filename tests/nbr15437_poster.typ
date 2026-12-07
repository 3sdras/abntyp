// Fixture de auditoria da ABNT NBR 15437:2006 (Pôsteres técnicos e científicos)
#import "/lib.typ": *

#show: academic-poster.with(
  titulo: "Normalização de Pôsteres Científicos",
  subtitulo: "estudo conforme a ABNT NBR 15437",
  autores: (
    (name: "Ana Paula Silva", affiliation: "Universidade Federal de Exemplo"),
    (name: "Bruno Lima Costa", affiliation: "Instituto Nacional de Pesquisa"),
  ),
  orientador: ("Prof. Dr. Carlos Souza", "Profa. Dra. Helena Martins"),
  instituicao: "Universidade Federal de Exemplo",
  departamento: "Departamento de Ciência da Informação",
  local: "Brasília, DF, Brasil",
  data: "Outubro de 2026",
  contato: "ana.silva@ufe.edu.br",
  texto-resumo: [
    Este trabalho avalia a apresentação visual de pôsteres técnicos e científicos segundo a ABNT NBR 15437:2006, verificando dimensões recomendadas, legibilidade a distância de um metro e organização dos elementos obrigatórios e opcionais.
  ],
  palavras-chave: ("pôster científico", "normalização", "ABNT NBR 15437"),
  num-colunas: 3,
  largura: 90cm,
  altura: 120cm,
  fonte: "Arial",
  tamanho-titulo: 72pt,
  tamanho-corpo: 24pt,
)

#poster-section(titulo: "Introdução")[
  O pôster técnico e científico sintetiza e divulga resultados de pesquisa de forma concisa e visualmente acessível.
]

#poster-section(titulo: "Resultados")[
  #poster-figure(
    table(
      columns: (1fr, auto),
      stroke: none,
      inset: 8pt,
      align: (left, center),
      table.hline(stroke: 1.5pt),
      [*Critério*], [*Conformidade*],
      table.hline(stroke: 0.75pt),
      [Dimensões (5.2)], [100%],
      [Legibilidade a 1 m (5.3)], [100%],
      table.hline(stroke: 1.5pt),
    ),
    legenda: "Avaliação de conformidade dos pôsteres analisados",
    origem: "Elaborado pelos autores (2026)",
  )

  #poster-highlight[
    *Destaque:* todos os elementos textuais mantêm corpo igual ou superior a 20 pt.
  ]
]

#poster-section(titulo: "Conclusão")[
  A adoção sistemática da NBR 15437:2006 assegura clareza visual e padronização editorial em eventos científicos.
]

#poster-references((
  [ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. *ABNT NBR 15437*: informação e documentação: pôsteres técnicos e científicos: apresentação. Rio de Janeiro: ABNT, 2006.],
  [INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. *Normas de apresentação tabular*. 3. ed. Rio de Janeiro: IBGE, 1993.],
))
