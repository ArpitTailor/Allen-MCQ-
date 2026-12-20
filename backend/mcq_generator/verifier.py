import re
from typing import Any, Dict, List, Optional, Tuple


STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "which", "what",
    "when", "where", "are", "was", "were", "has", "have", "had", "into",
    "about", "after", "before", "during", "only", "more", "less", "than",
    "all", "but", "not", "very", "such", "also", "other", "none", "both",
    "between", "remedy", "remedies", "symptom", "symptoms", "keynote",
    "allen", "keynotes", "characteristic", "following", "correct", "patient",
}


class MCQVerifier:
    """Validates structure, uniqueness, single correct answer, and PDF grounding."""

    VALID_KEYS = ("A", "B", "C", "D")

    @staticmethod
    def _tokenize(text: str) -> set:
        return {
            w for w in re.findall(r"[a-z]{3,}", text.lower())
            if w not in STOPWORDS
        }

    def verify(
        self,
        candidate: Dict[str, Any],
        source_chunk: Dict[str, Any],
    ) -> Tuple[bool, Optional[str]]:
        question_text = (candidate.get("question") or "").strip()
        if len(question_text) < 6:
            return False, "question_too_short"

        options = candidate.get("options")
        if not isinstance(options, dict):
            return False, "options_not_dict"

        option_values: List[str] = []
        for key in self.VALID_KEYS:
            val = (options.get(key) or "").strip()
            if not val:
                return False, f"empty_option_{key}"
            option_values.append(val)

        # Ensure all 4 options are distinct
        normalized_opts = {re.sub(r"\s+", " ", v.lower()) for v in option_values}
        if len(normalized_opts) != 4:
            return False, "duplicate_options"

        correct_option = (candidate.get("correct_option") or "").strip().upper()
        if correct_option not in self.VALID_KEYS:
            return False, "invalid_correct_option"

        explanation = (candidate.get("explanation") or "").strip()
        if len(explanation) < 25:
            return False, "explanation_too_short"

        page_number = candidate.get("page_number") or source_chunk.get("page_number")
        if not isinstance(page_number, int) or page_number <= 0:
            return False, "missing_page_number"

        # Grounding verification against source chunk text
        source_text = (source_chunk.get("text") or "").lower()
        remedy = (candidate.get("remedy") or source_chunk.get("remedy") or "").lower()
        correct_text = options[correct_option]
        evidence_quote = (candidate.get("evidence_quote") or "").strip()

        source_tokens = self._tokenize(source_text + " " + remedy)
        if not source_tokens:
            return False, "empty_source_tokens"

        # Check evidence quote overlap if provided
        if evidence_quote:
            quote_tokens = self._tokenize(evidence_quote)
            if quote_tokens:
                overlap_ratio = len(quote_tokens & source_tokens) / len(quote_tokens)
                if overlap_ratio < 0.35:
                    return False, "evidence_not_grounded_in_pdf"

        # Match-the-column & statement-wise questions combine multiple verified book lines
        if candidate.get("question_type") in ("match_column", "statement_wise") and evidence_quote:
            return True, None

        # Check that either the correct answer or the question stem shares meaningful terms with source PDF
        answer_tokens = self._tokenize(correct_text)
        stem_tokens = self._tokenize(question_text)
        answer_overlap = len(answer_tokens & source_tokens)
        stem_overlap = len(stem_tokens & source_tokens)

        if answer_overlap == 0 and stem_overlap < 2:
            return False, "insufficient_pdf_grounding"

        return True, None

