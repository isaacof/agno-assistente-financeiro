/* Demo offline do site — as mesmas contas de app/tools/custom.py e da
   carteira SQLite (scripts/demo.py). Tudo local, sem rede e sem chave. */

"use strict";

const BRL = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
});

function num(id, padrao) {
  const v = parseFloat(document.getElementById(id).value);
  return Number.isFinite(v) ? v : padrao;
}

function arredondar2(v) {
  return Math.round(v * 100) / 100;
}

/* 1) Celsius -> Fahrenheit: (C * 9/5) + 32 */
function atualizarCelsius() {
  const c = num("temp-c", 25);
  const f = arredondar2((c * 9) / 5 + 32);
  document.getElementById("out-celsius").textContent = `${c} °C = ${f} °F`;
}

/* 2) Variação percentual: (final - inicial) / inicial * 100 */
function atualizarVariacao() {
  const inicial = num("var-inicial", 100);
  const final = num("var-final", 110);
  const el = document.getElementById("out-variacao");
  if (inicial === 0) {
    el.textContent = "O valor inicial não pode ser zero.";
    return;
  }
  const variacao = arredondar2(((final - inicial) / inicial) * 100);
  const sinal = variacao > 0 ? "+" : "";
  el.textContent = `Variação de ${BRL.format(inicial)} → ${BRL.format(final)}: ${sinal}${variacao}%`;
}

/* 3) Juros compostos: valor * (1 + taxa/100) ^ meses */
function atualizarJuros() {
  const valor = num("juros-valor", 1000);
  const taxa = num("juros-taxa", 1);
  const meses = Math.max(0, Math.trunc(num("juros-meses", 12)));
  const montante = arredondar2(valor * Math.pow(1 + taxa / 100, meses));
  document.getElementById("out-juros").textContent =
    `${BRL.format(valor)} a ${taxa}% a.m. por ${meses} meses = ${BRL.format(montante)}`;
}

/* 4) Carteira: PETR4 100 @ 38,50 + VALE3 50 @ 62,00 = R$ 6.950,00 */
function atualizarCarteira() {
  const petrQtd = num("carteira-petr-qtd", 100);
  const petrPreco = num("carteira-petr-preco", 38.5);
  const valeQtd = num("carteira-vale-qtd", 50);
  const valePreco = num("carteira-vale-preco", 62);
  const petr = arredondar2(petrQtd * petrPreco);
  const vale = arredondar2(valeQtd * valePreco);
  const total = arredondar2(petr + vale);
  document.getElementById("out-carteira").textContent =
    `PETR4: ${BRL.format(petr)} + VALE3: ${BRL.format(vale)} = Total: ${BRL.format(total)}`;
}

function restaurarExemplo() {
  document.getElementById("carteira-petr-qtd").value = 100;
  document.getElementById("carteira-petr-preco").value = 38.5;
  document.getElementById("carteira-vale-qtd").value = 50;
  document.getElementById("carteira-vale-preco").value = 62;
  atualizarCarteira();
}

function ligar(id, fn) {
  document.getElementById(id).addEventListener("input", fn);
}

ligar("temp-c", atualizarCelsius);
ligar("var-inicial", atualizarVariacao);
ligar("var-final", atualizarVariacao);
ligar("juros-valor", atualizarJuros);
ligar("juros-taxa", atualizarJuros);
ligar("juros-meses", atualizarJuros);
ligar("carteira-petr-qtd", atualizarCarteira);
ligar("carteira-petr-preco", atualizarCarteira);
ligar("carteira-vale-qtd", atualizarCarteira);
ligar("carteira-vale-preco", atualizarCarteira);
document.getElementById("btn-exemplo").addEventListener("click", restaurarExemplo);

/* Valores iniciais (iguais aos do demo.py) */
atualizarCelsius();
atualizarVariacao();
atualizarJuros();
atualizarCarteira();
