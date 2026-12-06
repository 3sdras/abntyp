#import "/lib.typ": *
#show: normas-abnt.with(fonte: "Times New Roman")
#show: citacao-num-config.with(estilo: "parentheses")

= Testes Numérico NBR 10520

N01: #citacao-num-curta("barbosa", pagina: 34, estilo: "superscript", ponto: false)[tudo é viver] e segue a frase.

N02: #citacao-num-curta("ebook", localizacao: "local. 72", traducao: "nossa", grifo: "nosso")[ensino híbrido]

N03: #citar-num-apud("Freire, 1994", "barbosa", pagina-original: 13, pagina-consultada: 25).

#citacao-num-longa("barbosa", pagina: 34)[
  Primeiro parágrafo da citação direta longa no sistema numérico com recuo de 4 cm, fonte 10 pt e espaço simples entre linhas conforme ABNT NBR 10520:2023.

  Segundo parágrafo da mesma citação longa para verificar o espaçamento simples entre parágrafos internos
]

#bibliografia-numerica((
  ("barbosa", [BARBOSA, Rui. *Obras completas*. Rio de Janeiro: Ministério da Educação, 1945.]),
  ("ebook", [BACICH, Lilian. *Ensino híbrido*. Porto Alegre: Penso, 2015.]),
  ("naocitada", [OMITIDA, Obra. *Não deve gerar nota cinza*. 2020.]),
))
