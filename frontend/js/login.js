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

    const usuarios = [
        {
            email: "juliano_berdet@gymcontrol.com",
            senha: "admin123",
            nome: "Juliano Boavista Berdet",
            cargo: "admin",
            irPara: "dashboard.html"
        },
        {
            email: "admin@gymcontrol.com",
            senha: "123456",
            nome: "Admin",
            cargo: "admin",
            irPara: "dashboard.html"
        },
        {
            email: "aluno@teste.com",
            senha: "123456",
            nome: "Aluno Teste",
            cargo: "aluno",
            irPara: "aluno-dashboard.html"
        }
    ];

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
            const resposta = await fetch("/api/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ email, senha })
            });
            if (resposta.ok) {
                const dados = await resposta.json();
                localStorage.setItem("gymcontrol_token", dados.token);
                localStorage.setItem("gymcontrol_user", JSON.stringify(dados.user));

                if (lembrar?.checked) localStorage.setItem("gymcontrol_email", email);
                else localStorage.removeItem("gymcontrol_email");

                mostrarMsg("Login feito! Indo...", "#6ee7b7");
                setTimeout(() => {
                    if (dados.user.cargo === "admin") {
                        window.location.href = "dashboard.html";
                    } else {
                        window.location.href = "aluno-dashboard.html";
                    }
                }, 800);
                return;
            }
        } catch (e) {
            console.log("Sem backend, usando modo teste");
        }

        const achado = usuarios.find(u => u.email === email && u.senha === senha);

        btnEntrar.textContent = "Entrar →";
        btnEntrar.disabled = false;

        if (!achado) {
            mostrarMsg("E-mail ou senha incorretos!");
            return;
        }

        localStorage.setItem("gymcontrol_token", "logado-teste");
        localStorage.setItem("gymcontrol_user", JSON.stringify(achado));
        localStorage.setItem("gymcontrol_cargo", achado.cargo);

        if (lembrar?.checked) localStorage.setItem("gymcontrol_email", email);
        else localStorage.removeItem("gymcontrol_email");

        if (achado.cargo === "admin") {
            mostrarMsg(`Bem-vindo, ${achado.nome}! Indo pro painel de administrador...`, "#6ee7b7");
        } else {
            mostrarMsg(`Bem-vindo, ${achado.nome}! Indo pro seu treino...`, "#6ee7b7");
        }

        setTimeout(() => {
            window.location.href = achado.irPara;
        }, 800);
    }

    btnEntrar.addEventListener("click", fazerLogin);
    senhaInput.addEventListener("keydown", (e) => { if (e.key === "Enter") fazerLogin(); });
    emailInput.addEventListener("keydown", (e) => { if (e.key === "Enter") fazerLogin(); });
});