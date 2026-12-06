#import "/lib.typ": *

#show: relatorio.with(
  titulo: "Regressão Relatório Errata Multipágina",
  autores: "Maria da Silva",
  instituicao: "Universidade Exemplo",
  local: "Goiânia",
  ano: 2026,
  pagina-inicial: 11,
  paginacao: "todas",
)

#report-cover()
#report-title-page()
#errata(
  referencia: [SILVA, Maria da. *Teste*. Goiânia, 2026.],
  itens: range(1, 46).map(i => (folha: i, linha: 1, errado: "errado " + str(i), correto: "correto " + str(i))),
)
#sumario()

= Introdução
Texto do relatório em espaço simples.

== Subseção
Outro texto.
