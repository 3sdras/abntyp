// Teste de conformidade: NBR 6024:2012, NBR 6027:2012 e NBR 6028:2021
#import "../lib.typ": *

#show: normas-abnt

// NBR 6028:2021 — Resumo com referência opcional (4.1.5, 4.1.6) e palavras-chave (4.1.7)
#resumo(
  [Este resumo apresenta o objetivo geral, a metodologia aplicada, os principais resultados obtidos e as conclusões do trabalho em parágrafo único conforme a norma vigente para apresentação de resumos acadêmicos.],
  palavras-chave: ("auditoria", "conformidade", [#emph[Aedes aegypti]], [ABNT#footnote[Associação Brasileira de Normas Técnicas.]]),
  referencia: [AUTOR, Teste. *Auditoria normativa*: estudo de conformidade. Goiânia: UFG, 2026. 50 p. Disponível em: https://example.org/auditoria-completa-de-conformidade-abnt.],
)

// NBR 6028:2021 — Resumo em língua estrangeira com título em minúsculas e palavra-chave formatada terminando em ponto
#foreign-abstract(
  titulo: "Resumen",
  conteudo: [Resumen de prueba en español para verificar mayúsculas del título y espaciado exacto.],
  palavras-chave: ("auditoría", [_Aedes aegypti_.]),
  rotulo-palavras-chave: "Palabras clave",
)

// NBR 6027:2012 — Sumário com título em minúsculas e profundidade padrão (5 níveis)
#sumario(titulo: "Sumário")

// NBR 6024:2012 — Seções 1 a 5 (multilinha) + nível 6 (sem numeração progressiva)
= Seção primária com título suficientemente longo para quebrar em duas linhas na página A4 conforme a norma

Texto da seção primária.

== Seção secundária com título longo para verificar o alinhamento da segunda linha abaixo da primeira letra

Texto da seção secundária.

=== Seção terciária longa para verificar se a primeira linha fica alinhada à esquerda sem justificar

Texto da seção terciária.

==== Seção quaternária longa para testar recuo deslocado e presença no sumário padrão do pacote

Texto da seção quaternária.

===== Seção quinária longa para testar itálico e alinhamento sob a primeira letra da primeira palavra <quinto>

Texto da seção quinária.

====== Seção de sexto nível que ultrapassa o limite da seção quinária <sexto>

Texto da seção de sexto nível. Ver @sexto e @quinto.

Os itens seguintes testam alíneas e subalíneas:
+ primeira alínea com texto longo o suficiente para quebrar em duas linhas e verificar o alinhamento sob a primeira letra do texto da própria alínea;
  + primeira subalínea aninhada com texto longo o suficiente para quebrar em duas linhas e verificar o alinhamento sob a primeira letra do texto da própria subalínea;
  + segunda subalínea aninhada;
+ segunda alínea;
+ terceira;
+ quarta;
+ quinta;
+ sexta;
+ sétima;
+ oitava;
+ nona;
+ décima;
+ décima primeira;
+ décima segunda;
+ décima terceira;
+ décima quarta;
+ décima quinta;
+ décima sexta;
+ décima sétima;
+ décima oitava;
+ décima nona;
+ vigésima;
+ vigésima primeira;
+ vigésima segunda;
+ vigésima terceira;
+ vigésima quarta;
+ vigésima quinta;
+ vigésima sexta;
+ vigésima sétima;
+ vigésima oitava.

#subalineas[
- subalínea via função auxiliar com texto longo o suficiente para quebrar em duas linhas e testar o caractere travessão e o recuo.
]

#pagebreak()

// NBR 6028:2021 4.2 — Resenha e recensão
#resenha(
  [Análise concisa dos aspectos relevantes da obra em exame, sem enumeração de tópicos.],
  referencia: [SILVA, João. *Manual de normalização*. São Paulo: Atlas, 2025.],
  autor: "Maria Oliveira",
)

// NBR 6024:2012 4.1 h + NBR 6027:2012 5.4 — Títulos sem indicativo (centralizados)
// e apêndices de comprimentos variados para testar número de página sempre à direita no sumário
#titulo-sem-num[REFERÊNCIAS]
#apendice("A", "Questionário")
#apendice("B", "Questionário aplicado aos participantes da pesquisa de campo em conformidade")
#apendice("C", "Questionário aplicado aos participantes da pesquisa de campo em conformidade normativa ABNT")
#apendice("D", "Questionário aplicado aos participantes da pesquisa de campo em conformidade normativa ABNT completo")
#anexo("A", "Documento")
