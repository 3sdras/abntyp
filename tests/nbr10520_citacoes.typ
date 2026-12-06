#import "/lib.typ": *
#show: normas-abnt.with(fonte: "Times New Roman")

= Testes Autor-Data NBR 10520

R01A: #apud("Cagliari", 1986, <suassuna1995>, 55, pagina-original: 104) e @suassuna1998.

R02: #pag(<anteprojeto1987>, 55).

R03: #apud("Freire", 1994, <aflor1995>, 4).

R04A: @barbosaC1958 e #pag(<barbosaO1958>).

R04B: #pag(<reeside1927a>) e @reeside1927b.

R05A: #citar-anos(<dreyfuss1989>, <dreyfuss1991>, <dreyfuss1995>).

R05B: #citar-anos(<cruz1998>, <cruz1999>, <cruz2000>, frase: true).

R07: @evento2020.

R14: #citacao-curta("Silva", 2023, 10)[
  texto sem espaços nas pontas
].

R15A: #citar-etal("Maciel", 2019, pagina: 163).

R15B: #citar-id(2006, volume: 1, pagina: 12) | #citar-ibid(pagina: 52) | #citar-opcit("Minayo", pagina: 23) | #citar-loccit("Shakespeare") | #citar-passim("Bechara", 2009) | #citar-cf("Caldeira", 1992) | #citar-etseq("Faria", 1994, 17).

R18: #pag(<brody2004>, localizacao: "slide 2", traducao: "nossa", grifo: "nosso").

R19: #citar-varios((("Silva", 2020), ("Ávila", 2019), ("Costa", 2021))).

R20: #apud("Freire", 1994, <suassuna1995>, 55, pagina-original: 13, frase: true).

T16: #citar-anos(<cruz1990>, <cruz1991>) e #pag(<dreyfuss1991>, autor: "Hubert Dreyfuss").

T17: #citar-anos(<cni1993>, <cni1995>, frase: true).

#citacao-longa("Nichols", 1993, 181)[
  A teleconferência permite ao indivíduo participar de um encontro nacional ou regional sem a necessidade de deixar seu local de origem. Tipos comuns de teleconferência incluem o uso da televisão, telefone e computador
]

#referencias(read("nbr10520_citacoes.bib"))
