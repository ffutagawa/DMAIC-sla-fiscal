// Alterna entre os diagramas AS-IS e TO-BE. Sem JavaScript, os dois aparecem em sequência.
document.documentElement.classList.add("js");

document.querySelectorAll("[data-process]").forEach((caixa) => {
  const botoes = caixa.querySelectorAll("[data-view]");
  const mostrar = (id) => {
    botoes.forEach((botao) => botao.setAttribute("aria-pressed", String(botao.dataset.view === id)));
    caixa.querySelectorAll(".diagram").forEach((diagrama) => { diagrama.hidden = diagrama.id !== id; });
  };
  botoes.forEach((botao) => botao.addEventListener("click", () => mostrar(botao.dataset.view)));
  mostrar("to-be");
});
