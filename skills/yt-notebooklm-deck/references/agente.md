# Agente: playlist do YouTube → decks McKinsey automáticos

## Conclusão
Rode o agente **localmente, no seu Mac**, com um agendamento diário que lê uma playlist dedicada. Isso custa zero tokens na geração (quem gera é o NotebookLM), e o Claude entra só no fim de semana para revisar e arquivar no Second Brain.

## Árvore de decisão
```
Quer automação 100% sem tokens?
├─ Sim → Opção A: launchd/cron + yt_deck.py        (recomendada)
└─ Não, quero QA + nota no Second Brain automáticos
   ├─ Mac ligado durante o dia? → Opção B: tarefa agendada do Claude (desktop/Cowork)
   └─ Precisa rodar na nuvem?   → Opção C (não recomendada: o cookie do Google expira e há bloqueio de rede)
```

## Passo 0 — Fonte dos vídeos (vale para todas as opções)
- O "Assistir mais tarde" do YouTube **não é acessível** por API desde 2016 → crie a playlist **"📥 Deck"**
- Visibilidade **Não listada** = funciona sem cookies. **Privada** = use `--cookies-browser chrome`
- Ritual: viu um vídeo que vale a pena → "Salvar" → "📥 Deck" (1 clique, também pelo celular)
- Copie a URL da playlist: `https://www.youtube.com/playlist?list=PL...`

## Passo 1 — Setup (uma vez só, ~10 min)
```bash
pip install -U notebooklm-py yt-dlp python-pptx
notebooklm login                  # abre o navegador, para logar na sua conta Google
notebooklm language set pt_BR
notebooklm status                 # deve mostrar "Authenticated as ..."
```
Copie a pasta da skill para `~/.claude/skills/yt-notebooklm-deck/` (no Claude.ai: Settings → Capabilities → Skills → Upload, com o `.zip` da pasta).

Teste manual com 1 vídeo:
```bash
python ~/.claude/skills/yt-notebooklm-deck/scripts/yt_deck.py "https://youtu.be/XXXX" --out "~/Obsidian/Second Brain/Resources/Decks"
```

## Opção A — launchd (macOS), diária às 7h40, sem tokens
Arquivo `~/Library/LaunchAgents/com.user.ytdeck.plist`:
```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.user.ytdeck</string>
  <key>ProgramArguments</key><array>
    <string>/bin/zsh</string><string>-lc</string>
    <string>python3 ~/.claude/skills/yt-notebooklm-deck/scripts/yt_deck.py --playlist "https://www.youtube.com/playlist?list=PL..." --out "$HOME/Obsidian/Second Brain/Resources/Decks" --limit 5 --cookies-browser chrome</string>
  </array>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>7</integer><key>Minute</key><integer>40</integer></dict>
  <key>StandardOutPath</key><string>/tmp/ytdeck.log</string>
  <key>StandardErrorPath</key><string>/tmp/ytdeck.err</string>
</dict></plist>
```
```bash
launchctl load ~/Library/LaunchAgents/com.user.ytdeck.plist
launchctl start com.user.ytdeck     # roda agora, para testar
```
Resultado: todo dia, ao começar o trabalho, os decks novos já estão na pasta `Decks/` do vault, com o PDF para ler no celular.

## Opção B — Tarefa agendada do Claude (com QA + Second Brain)
No Claude Desktop/Cowork: **Scheduled tasks → New**, frequência diária (ou sábado de manhã, no seu bloco de organização semanal), com o prompt:
```
Use a skill yt-notebooklm-deck em modo agente (--yes):
1. Rode yt_deck.py na playlist <URL> com --limit 5, saída em <vault>/Resources/Decks.
2. Para cada deck novo: rode qa_deck.py; revise os slides reprovados com revise-slide (máx. 2 rodadas).
3. Rode a skill youtube-to-md em cada vídeo novo e linke o deck no frontmatter.
4. Responda com uma tabela: vídeo | tese em 1 linha | prioridade (Alta/Média/Baixa para Neurocraft, Residence Care e Carreira) | link do deck.
Vídeos com erro ficam pendentes para a próxima execução; não apague notebooks.
```
- Para economizar tokens: use Haiku/Sonnet nos passos 1–3 e um modelo forte só na priorização do passo 4
- Alternativa sem o desktop: `claude -p "<prompt acima>" --allowedTools "Bash,Read,Write"` dentro do launchd da Opção A

## Opção C — Nuvem (evitar)
- Exige liberar `notebooklm.google.com` na rede e guardar `NOTEBOOKLM_AUTH_JSON` (um cookie de sessão Google, ou seja, uma credencial sensível) no ambiente
- O cookie expira e quebra o agente em silêncio. Use só se não tiver uma máquina sempre ligada

## Operação e manutenção
| Sintoma | Ação |
|---|---|
| `não autenticado` | `notebooklm login` (o cookie expira a cada algumas semanas) |
| Vídeo `pending` no `state.json` | Rate limit do Google: é retomado sozinho na próxima execução |
| `yt-dlp` com erro 429/bot | `pip install -U yt-dlp` + `--cookies-browser chrome` |
| Deck genérico ou com títulos-rótulo | Ajustar `references/mckinsey_prompt.md`; rodar `qa_deck.py` |
| Muitos notebooks acumulados | Rodar com `--cleanup` (apaga cada notebook após o download) |

Gerado com apoio do ClaudeIA
