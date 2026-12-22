// Menu mobile
document.addEventListener("DOMContentLoaded", () => {
  const menuBtn = document.getElementById("mobile-menu-btn");
  const mobileMenu = document.getElementById("mobile-menu");

  if (menuBtn && mobileMenu) {
    menuBtn.addEventListener("click", () => {
      mobileMenu.classList.toggle("hidden");
    });
  }

  // Máscara simples de telefone brasileiro
  document.querySelectorAll('input[name="telefone"]').forEach((input) => {
    input.addEventListener("input", (e) => {
      let v = e.target.value.replace(/\D/g, "").slice(0, 11);
      if (v.length > 6) {
        v = `(${v.slice(0, 2)}) ${v.slice(2, 7)}-${v.slice(7)}`;
      } else if (v.length > 2) {
        v = `(${v.slice(0, 2)}) ${v.slice(2)}`;
      }
      e.target.value = v;
    });
  });
});

// Modal de movimentação de estoque
function abrirModalMovimentacao(produtoId, produtoNome, saldoAtual, tipoPadrao) {
  const modal = document.getElementById("modal-movimentacao");
  const form = document.getElementById("form-movimentacao");
  const titulo = document.getElementById("modal-produto-nome");
  const saldo = document.getElementById("modal-produto-saldo");
  const selectTipo = document.getElementById("modal-tipo");

  if (!modal || !form) return;
  form.action = `/estoque/${produtoId}/movimentar`;
  titulo.textContent = produtoNome;
  saldo.textContent = `${saldoAtual} un.`;
  selectTipo.value = tipoPadrao || "SAIDA";
  modal.classList.remove("hidden");
  modal.classList.add("flex");
}

function fecharModalMovimentacao() {
  const modal = document.getElementById("modal-movimentacao");
  if (!modal) return;
  modal.classList.add("hidden");
  modal.classList.remove("flex");
}
