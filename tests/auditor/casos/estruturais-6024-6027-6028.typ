// Casos adversariais para auditoria das NBR 6024:2012, NBR 6027:2012 e NBR 6028:2021.
// Cobre:
// 1. Referência cruzada @rótulo a título de nível 6 (sem "Seção " vazio) e nível 5.
// 2. Palavra-chave formatada (itálico) terminando em ponto sem gerar ponto duplo (..).
// 3. Série de apêndices de comprimentos variados no sumário (número de página sempre à direita).
#import "/lib.typ": *

#show: normas-abnt

#resumo(
  [Resumo de teste com palavra-chave formatada terminando em ponto para verificar ausência de ponto duplo.],
  palavras-chave: ("gestação", [_Aedes aegypti_.]),
)

#sumario()

= Seção primária
== Seção secundária
=== Seção terciária
==== Seção quaternária
===== Seção quinária <quinto>
====== Seção de sexto nível <sexto>

Ver @sexto e @quinto.

#let base = "QUESTIONÁRIO APLICADO AOS PARTICIPANTES DA PESQUISA DE CAMPO EM CONFORMIDADE NORMATIVA ABNT COM DETALHAMENTO COMPLETO DE DADOS"
#let letras = ("A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L")
#for (i, comp) in range(42, 114, step: 6).enumerate() {
  apendice(letras.at(i), base.clusters().slice(0, comp).join().trim())
}
