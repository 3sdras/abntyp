#import "/lib.typ": *

#show: dados.with(
  titulo: "Regressão Frente-Verso",
  autor: "Maria da Silva",
  instituicao: "Universidade Exemplo",
  local: "Goiânia",
  ano: 2026,
  natureza: "Dissertação",
  objetivo: "para obtenção do título de Mestre.",
  orientador: "Prof. Dr. João Souza",
  palavras-chave: ("ABNT", "frente-verso"),
)

#show: normas-abnt.with(fonte: "Times New Roman", frente-verso: true)

#capa()
#folha-rosto()
#ficha-catalografica[Ficha catalográfica no verso da folha de rosto.]
#errata(
  referencia: [SILVA, Maria da. *Teste*. Goiânia, 2026.],
  itens: ((folha: 1, linha: 1, errado: "a", correto: "b"),),
)
#resumo[Resumo de teste.]
#sumario()

= Introdução
Texto do anverso.
#pagebreak()
Texto do verso.
= Desenvolvimento
Segunda seção primária.
