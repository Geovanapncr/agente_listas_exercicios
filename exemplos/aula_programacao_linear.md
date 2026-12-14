# Aula 3 — Introdução à Programação Linear

## 1. O que é um problema de Programação Linear (PL)

Um problema de programação linear busca maximizar ou minimizar uma função objetivo linear,
sujeita a um conjunto de restrições lineares (igualdades ou desigualdades) e, em geral,
a restrições de não negatividade das variáveis.

Forma geral de maximização:

    max  z = c1*x1 + c2*x2 + ... + cn*xn
    s.a. a11*x1 + ... + a1n*xn <= b1
         ...
         am1*x1 + ... + amn*xn <= bm
         x1, ..., xn >= 0

Os elementos de um modelo são: variáveis de decisão, função objetivo, restrições e
parâmetros (coeficientes c, a e b).

## 2. Exemplo de modelagem: fábrica de mesas e cadeiras

Uma fábrica produz mesas (x1) e cadeiras (x2). Cada mesa dá lucro de R$ 40 e cada cadeira
de R$ 30. Uma mesa usa 2 horas de carpintaria e 1 hora de pintura; uma cadeira usa 1 hora de
carpintaria e 1 hora de pintura. Há 100 horas de carpintaria e 80 horas de pintura por semana.

    max  z = 40*x1 + 30*x2
    s.a. 2*x1 + x2 <= 100   (carpintaria)
         x1 + x2   <= 80    (pintura)
         x1, x2 >= 0

## 3. Método gráfico

Para problemas com duas variáveis, desenhamos cada restrição no plano (x1, x2). A interseção
de todos os semiplanos forma a região factível. Se a região factível é limitada e não vazia,
a solução ótima ocorre em um vértice (ponto extremo) dessa região.

No exemplo da fábrica, os vértices são (0,0), (50,0), (20,60) e (0,80).
Avaliando z: z(0,0)=0, z(50,0)=2000, z(20,60)=2600, z(0,80)=2400.
Logo a solução ótima é x1=20, x2=60, com lucro z=2600.

## 4. Casos especiais

- **Solução ótima múltipla:** a função objetivo é paralela a uma restrição ativa; há infinitas soluções ótimas.
- **Problema ilimitado:** a função objetivo pode crescer indefinidamente dentro da região factível.
- **Problema infactível:** as restrições são contraditórias e a região factível é vazia.

## 5. Forma padrão e variáveis de folga

Para aplicar o método simplex, o problema é escrito na forma padrão: todas as restrições como
igualdades com lado direito não negativo e todas as variáveis não negativas.
Uma restrição do tipo <= recebe uma variável de folga s >= 0:

    2*x1 + x2 <= 100   vira   2*x1 + x2 + s1 = 100

Uma restrição do tipo >= recebe uma variável de excesso, que é subtraída.

## 6. Ideia do método simplex

O simplex parte de uma solução básica factível (um vértice) e caminha para vértices vizinhos
que melhoram a função objetivo. Em cada iteração:

1. escolhe a variável que entra na base (a de coeficiente mais negativo na linha de z, na maximização);
2. escolhe a variável que sai pelo teste da razão mínima (b_i / a_ij para a_ij > 0);
3. faz o pivoteamento.

O algoritmo para quando nenhum coeficiente da linha de z é negativo: a solução atual é ótima.
