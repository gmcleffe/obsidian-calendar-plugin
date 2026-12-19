---
name: yt-notebooklm-deck
description: Transforma vídeos do YouTube (link, lista ou playlist) em resumo executivo .pptx no padrão McKinsey (títulos que afirmam algo, pirâmide de Minto, estrutura SCR) gerado pelo NotebookLM, com revisão de qualidade e nota .md opcional para o Second Brain. Use quando o usuário pedir "resumo em PPT/slides/deck de vídeo do YouTube", "NotebookLM deck" ou processar a playlist de vídeos salvos.
---

# YouTube → NotebookLM → Deck McKinsey (.pptx)

**Tese:** o NotebookLM lê a transcrição e gera os slides de graça e bem ancorados na fonte; o Claude só orquestra e revisa. Custo de tokens fica baixo, porque a geração pesada roda no Google.

## Dependências (skills e ferramentas)
- `notebooklm-py` (CLI `notebooklm`): `pip install notebooklm-py`, depois `notebooklm login` uma vez, no navegador
- `yt-dlp`: só para expandir playlists (`pip install yt-dlp`)
- `python-pptx`: revisão de qualidade (`pip install python-pptx`)
- Opcional: skill `youtube-to-md` para gerar a nota do Second Brain do mesmo vídeo

## Pipeline (Agentic Planning)

1. **Verificar ambiente** (roda sem pedir confirmação)
   - `notebooklm status` deve mostrar "Authenticated as". Se falhar, peça ao usuário para rodar `notebooklm login`
2. **Resolver a entrada**
   - 1 link, ou vários → 1 notebook por vídeo (padrão)
   - `--merge` → 1 notebook com vários vídeos, gerando um deck comparativo (ex.: 3 vídeos sobre o mesmo tema)
   - Playlist → `scripts/yt_deck.py --playlist <url>` (expande com yt-dlp e pula IDs já processados em `state.json`)
3. **Gerar** (o script faz tudo, de ponta a ponta)
   ```bash
   python scripts/yt_deck.py "<url>" --out "<pasta>/Decks" --lang pt_BR
   ```
   - Cria o notebook "YT | <título>", adiciona a fonte YouTube e espera o processamento
   - `generate slide-deck --format detailed --prompt-file references/mckinsey_prompt.md --wait --retry 3`
   - `download slide-deck --format pptx` (também gera o PDF, para leitura no celular)
4. **Revisar qualidade** (`scripts/qa_deck.py <arquivo.pptx>`)
   - Reprova título com menos de 5 palavras, sem verbo ou com cara de rótulo ("Introdução", "Contexto"), e slide com mais de 60 palavras
   - Para cada slide reprovado: `notebooklm generate revise-slide "<reescreva o título como uma conclusão em uma frase>" --artifact <id> --slide N --wait` (no máximo 2 rodadas)
5. **Second Brain** (opcional, se o usuário pedir ou se o modo agente estiver ligado)
   - Rodar a skill `youtube-to-md` no mesmo link e linkar o deck no frontmatter (`deck: [[...pptx]]`)
6. **Reportar** em 3 linhas: o deck gerado, a conclusão principal do vídeo e quantos slides foram revisados

## Regras de autonomia
- `generate` e `download` são demorados e escrevem arquivos: no chat, peça confirmação uma vez por lote. No modo agente (`--yes` ou execução agendada), siga sem perguntar
- Nunca apague notebooks sem pedir. Use `--cleanup` só se o usuário quiser economizar espaço no NotebookLM
- Rate limit do Google: `--retry 3`. Se ainda falhar, deixe o vídeo `pending` em `state.json` e tente na próxima execução

## Padrão McKinsey exigido (resumo do `references/mckinsey_prompt.md`)
- Slide 1 = resumo executivo: a resposta primeiro (pirâmide de Minto)
- Fluxo SCR: Situação, Complicação, Resolução
- Todo título afirma uma conclusão (action title) e deve passar no teste: lendo só os títulos, entende-se o vídeo
- 1 mensagem por slide, no máximo 3–5 bullets, números sempre com a unidade
- Penúltimo slide: "So what" (implicações e próximos passos). Último slide: fontes, com timestamps

## Limitações conhecidas
- O visual é do NotebookLM: o padrão McKinsey vale para a estrutura e o texto, não para o template de marca. Para aplicar um template corporativo, passe o .pptx pela skill `pptx`
- Se o .pptx exportado vier com slides em imagem (sem texto editável), o `qa_deck.py` marca "sem título": nesse caso, faça a revisão visual pelo PDF, lendo os títulos slide a slide
- Vídeos sem legenda: o NotebookLM falha ao importar → use o fallback do `youtube-to-md` (Whisper) e adicione a transcrição como fonte de texto (`source add --type text`)
- "Assistir mais tarde" não é acessível por API → use uma playlist dedicada (ver `references/agente.md`)

Gerado com apoio do ClaudeIA
