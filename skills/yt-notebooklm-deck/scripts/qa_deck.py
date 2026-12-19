#!/usr/bin/env python3
"""QA McKinsey de um .pptx: títulos devem ser action titles; slides enxutos.

Uso: python qa_deck.py deck.pptx  -> imprime JSON com slides reprovados (índice 0-based)
Saída usada para `notebooklm generate revise-slide ... --slide N`.
"""
import json, re, sys
from pptx import Presentation

LABELS = {"introdução", "introducao", "contexto", "agenda", "conclusão", "conclusao", "resumo",
          "visão geral", "overview", "background", "próximos passos", "fontes", "referências", "perguntas"}
VERB_HINT = re.compile(r"\b\w+(am|em|ou|aram|eram|iram|a|e|ar|er|ir|ndo|ado|ido|á|ão)\b", re.I)
MAX_WORDS = 60


def check(path):
    issues = []
    slides = list(Presentation(path).slides)
    for i, s in enumerate(slides):
        title = (s.shapes.title.text if s.shapes.title is not None else "").strip()
        body = " ".join(sh.text_frame.text for sh in s.shapes
                        if sh.has_text_frame and sh != s.shapes.title)
        words = len(body.split())
        last = i == len(slides) - 1  # slide de fontes pode ser rótulo/longo
        probs = []
        if not title:
            probs.append("sem título (pode ser imagem: revisar visualmente)")
        elif not last:
            if title.lower().strip(" :.") in LABELS or len(title.split()) < 5:
                probs.append("título é rótulo, não conclusão")
            elif not VERB_HINT.search(title):
                probs.append("título sem verbo aparente")
        if words > MAX_WORDS and not last:
            probs.append(f"texto denso ({words} palavras > {MAX_WORDS})")
        if probs:
            issues.append({"slide": i, "title": title, "problems": probs})
    return {"file": path, "slides": len(slides), "failed": issues,
            "titles_storyline": [(s.shapes.title.text if s.shapes.title is not None else "") for s in slides]}


if __name__ == "__main__":
    print(json.dumps(check(sys.argv[1]), ensure_ascii=False, indent=2))
