# 🗂 Tela Arrumada

**Guarda a posição dos ícones da área de trabalho e devolve tudo no lugar depois de jogar. Avisa quando o monitor voltou para 60 Hz.**

![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6) ![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB) ![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green) ![Grátis](https://img.shields.io/badge/pre%C3%A7o-gr%C3%A1tis-brightgreen)

*[Read in English](README.md)* · **[Instalar](#instalar)** · **[Tutoriais em português](https://pcsemdordecabeca.blogspot.com)** · **[Apoiar com Pix](#apoie)**

### Resolve problemas como

- "Os ícones da área de trabalho mudam de lugar sozinhos depois de jogar."
- "Joguei CS em 4:3 esticado e meus ícones ficaram todos bagunçados."
- "O Windows embaralhou meus ícones depois de atualizar/reiniciar."
- "Meu monitor de 144 Hz voltou para 60 Hz e eu nem percebi."
- "Como salvar a posição dos ícones no Windows 11?"

### O que ele faz

- 📌 **Guardar a posição dos ícones** — um clique guarda onde está cada ícone, junto com a resolução e o layout dos monitores. Ficam até 10 arranjos (⭐ favoritos nunca saem).
- ↩ **Pôr os ícones no lugar** — um clique devolve tudo. Antes, ele guarda a bagunça atual para você poder **desfazer**. Ícones apagados são ignorados; ícones novos ficam onde estão.
- 🎮 **Sozinho depois do jogo** (opcional) — quando um jogo em tela cheia muda a resolução e ela volta ao normal, ele espera 3 segundos e põe os ícones no lugar, com um aviso "Clique aqui para desfazer".
- 🖥 **Monitor no Hz máximo** — mostra o Hz atual e o máximo de cada monitor, troca com um clique (com o mesmo teste de 15 segundos do Windows: se a imagem não voltar, volta sozinho) e avisa quando um monitor cai abaixo do máximo.
- 💡 **Por que isso acontece?** — explicação simples e atalhos para as telas certas do Windows.
- Fica na bandeja (perto do relógio), inicia com o Windows se você quiser, em inglês e português (Brasil).

> Windows 10/11 · Python 3.10+ (só biblioteca padrão) · Licença MIT · Sem coleta de dados

## Instalar

**Jeito fácil:** baixe [`Instalar-Tela-Arrumada.cmd`](Instalar-Tela-Arrumada.cmd) e dê dois cliques. Ele:

1. confere o Python e o Git (e oferece instalar pelo `winget` se faltarem);
2. baixa o programa para `%LOCALAPPDATA%\Programs\TelaArrumada`;
3. cria os atalhos (área de trabalho + iniciar com o Windows) e abre o programa.

**Manual:**

```powershell
git clone https://github.com/Folgado/tela-arrumada.git
cd tela-arrumada
powershell -ExecutionPolicy Bypass -File .\instalar.ps1
```

Ou só rodar, sem atalhos: `pythonw tela_arrumada.pyw`. O programa abre em inglês; para português, vá em ⚙ Settings › Language › Português (Brasil).

### Atualizar

Clique em **⟳ Atualizar programa** (canto inferior esquerdo). Ele faz `git pull` e reinicia. Se você ligar "Procurar versão nova ao abrir" em Configurações, uma faixa amarela aparece quando há versão nova.

## Usar

| Página | O que dá para fazer |
|---|---|
| 🏠 Início | Último arranjo guardado, botões Guardar / Pôr no lugar / Desfazer, Hz de cada monitor e o interruptor "Pôr os ícones no lugar sozinho". |
| 📌 Ícones | Lista de arranjos (nome, data, resolução, nº de ícones): pôr no lugar, ⭐ favoritar, renomear, apagar, desfazer. |
| 🖥 Monitores | Hz atual × máximo na resolução atual, botão "Usar N Hz" com volta automática, aviso quando cair. |
| 💡 Por que isso acontece? | Organizar automaticamente, escala diferente entre monitores, jogos em tela cheia exclusiva — e como evitar. |
| ⚙ Configurações | Idioma, iniciar com o Windows, fechar para a bandeja, automático, aviso de Hz, atualizações, pasta de dados. |
| 💜 Apoiar o projeto | Chave Pix e outras formas de ajudar. |

## Perguntas frequentes

**Funciona com 2 monitores (ou TV)?** Sim. Cada arranjo guarda o layout dos monitores. Se ele estiver diferente na hora de restaurar (TV desligada, por exemplo), o programa avisa e pergunta se quer restaurar mesmo assim. A restauração automática só acontece com o mesmo layout.

**Precisa de administrador?** Não. Nada no programa pede administrador.

**Mexe nos jogos ou no anticheat?** Não. Ele nunca abre, lê ou toca em processos, memória ou arquivos de jogos, e não usa hooks nem overlays. Só conversa com a área de trabalho do Windows (pela interface oficial do Shell) e com as APIs de vídeo do Windows. Ele apenas percebe que a resolução mudou, como qualquer janela do Windows percebe.

**E se eu apagar um ícone?** Ele é ignorado na restauração (aparece numa lista "não encontrados"). Ícones novos, que não estavam no arranjo, ficam onde estão.

**E o OneDrive na área de trabalho?** Funciona. Os ícones são reconhecidos pelo nome do arquivo dentro da área de trabalho, então mudar a pasta da área de trabalho para o OneDrive não atrapalha.

**É grátis mesmo?** Sim. Sem anúncios, sem versão paga e sem coleta de dados.

**Mais dúvidas e passo a passo:** veja os [tutoriais em português](https://pcsemdordecabeca.blogspot.com).

## Privacidade

- Nada é enviado para a internet. A única conexão é o `git` deste repositório quando você pede para atualizar (ou liga a procura de versão nova).
- Os dados ficam em `%LOCALAPPDATA%\TelaArrumada`, em JSON legível: configurações e arranjos (nomes e posições dos ícones). Veja [PRIVACIDADE.md](PRIVACIDADE.md).

## Segurança

- Nunca pede administrador, nunca executa comandos pelo shell e chama as ferramentas do Windows pelo caminho completo.
- Toda mudança tem volta: restaurar guarda o arranjo anterior (Desfazer) e trocar o Hz volta sozinho se você não confirmar.
- Achou uma vulnerabilidade? Veja [SECURITY.md](SECURITY.md).

## Apoie

A Tela Arrumada é gratuita. Se ela facilita o seu dia, considere apoiar o desenvolvimento:

- 💠 **Pix** (chave aleatória): `8fdf6d27-f792-4caf-8461-f8955889804c` — a mesma chave aparece na página **💜 Apoiar o projeto**, dentro do programa.
- ⭐ Dê uma estrela no repositório: ajuda outras pessoas a encontrarem o programa.
- 📣 Indique para amigos que jogam.

Do mesmo autor: [🎛 Central de Dispositivos](https://github.com/Folgado/central-de-dispositivos) — controles, som e monitores do Windows num lugar só.

## Licença

[MIT](LICENSE) — use, modifique e distribua à vontade.
