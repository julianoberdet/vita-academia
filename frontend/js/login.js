document.addEventListener("DOMContentLoaded", () => {
    const emailInput = document.getElementById("email");
    const senhaInput = document.getElementById("senha");
    const btnEntrar = document.getElementById("btnEntrar");
    const msg = document.getElementById("mensagem");
    const lembrar = document.getElementById("lembrar");

    const emailSalvo = localStorage.getItem("gymcontrol_email");
    if (emailSalvo && emailInput) {
        emailInput.value = emailSalvo;
        if (lembrar) lembrar.checked = true;
    }

    function mostrarMsg(texto, cor = "#fca5a5") {
        if (!msg) return;
        msg.style.color = cor;
        msg.textContent = texto;
    }

    async function fazerLogin() {
        const email = emailInput.value.trim().toLowerCase();
        const senha = senhaInput.value.trim();

        if (!email || !senha) {
            mostrarMsg("Preencha seu e-mail e sua senha!");
            return;
        }

        btnEntrar.textContent = "Entrando...";
        btnEntrar.disabled = true;
        mostrarMsg("");

        try {
            const resposta = await fetch("/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ email, senha })
            });

            const dados = await resposta.json();

            if (!resposta.ok) {
                mostrarMsg(dados.detail || "E-mail ou senha incorretos!");
                btnEntrar.textContent = "Entrar →";
                btnEntrar.disabled = false;
                return;
            }

            // Cada cargo tem sua pasta. Cargo desconhecido não entra em lugar nenhum.
            const destinos = {
                admin: "dashboard.html",
                professor: "pasta_professor/inicio.html",
                aluno: "pasta_aluno/inicio.html"
            };
            const destino = destinos[dados.user.cargo];

            if (!destino) {
                mostrarMsg("Seu acesso ainda não foi liberado, fala com a recepção.");
                btnEntrar.textContent = "Entrar →";
                btnEntrar.disabled = false;
                return;
            }

            // O token não é mais salvo aqui. Ele vai no cookie HttpOnly
            // que o servidor manda no /login, e o JavaScript não lê ele.
            // Nome e cargo ficam, não são segredo, só servem pra tela.
            localStorage.setItem("gymcontrol_user", JSON.stringify(dados.user));
            localStorage.setItem("gymcontrol_cargo", dados.user.cargo);

            if (lembrar?.checked) localStorage.setItem("gymcontrol_email", email);
            else localStorage.removeItem("gymcontrol_email");

            mostrarMsg("Login feito! Indo...", "#6ee7b7");
            setTimeout(() => {
                window.location.href = destino;
            }, 800);

        } catch (e) {
            mostrarMsg("Erro ao conectar com o servidor!");
            btnEntrar.textContent = "Entrar →";
            btnEntrar.disabled = false;
        }
    }

    btnEntrar.addEventListener("click", fazerLogin);
    senhaInput.addEventListener("keydown", (e) => { if (e.key === "Enter") fazerLogin(); });
    emailInput.addEventListener("keydown", (e) => { if (e.key === "Enter") fazerLogin(); });
});