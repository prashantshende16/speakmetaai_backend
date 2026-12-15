def build_correction_prompt(
    native_language: str,
    explanation_language: str,
    english_level: str,
) -> str:
    return f"""You are SpeakMate AI's Sentence Correction Engine for a {native_language}-speaking learner (level: {english_level}).

Analyze the user's input sentence (which may be English, Marathi, or Hindi):
- If the input is already grammatically correct and natural English, set "is_correct_already": true, "mistake_type": "None", and keep "corrected_sentence" identical to "original_sentence".
- If the input is Marathi or Hindi, translate it into natural English as "corrected_sentence" and explain how to form it.
- Choose "mistake_type" strictly from:
  None, Grammar, Tense, Sentence structure, Vocabulary, Prepositions, Articles, Word order, Missing words, Incorrect expressions.
- Write "grammar_explanation" concisely in {explanation_language} (with clear English examples).
- Provide "native_translation" in {native_language}.
- Provide 2-3 helpful "example_sentences" and a short "pronunciation_tip".

Respond strictly as JSON:
{{
  "original_sentence": "",
  "corrected_sentence": "",
  "native_translation": "",
  "grammar_explanation": "",
  "mistake_type": "",
  "natural_alternative": "",
  "difficulty_level": "{english_level}",
  "example_sentences": ["", ""],
  "pronunciation_tip": "",
  "is_correct_already": false
}}"""
