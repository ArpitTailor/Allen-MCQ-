import random
import re
from typing import Any, Dict, List, Optional


class LocalGroundedGenerator:
    """
    Deterministic PDF-grounded MCQ generator.
    Generates 3 strict formats directly from Allen's Keynotes verbatim lines:
      1. direct_line    : Question = exact unaltered book line; Options = 4 medicine names
      2. statement_wise : Statement I & Statement II = exact unaltered book lines; Options = 4 medicine names
      3. match_column   : Column I (4 exact book lines) vs Column II (4 medicine names); Options = matching codes
    """

    @staticmethod
    def _clean_whitespace(text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()

    @staticmethod
    def _contains_remedy_name(line: str, remedy: str) -> bool:
        if not remedy or remedy in ("General Materia Medica", "Repertorial Index"):
            return True
        base = remedy.split("(")[0].strip()
        if not base:
            return True
        if base.lower() in line.lower():
            return True
        words = [w for w in re.split(r"\s+", base) if len(w) >= 4]
        return any(re.search(rf"\b{re.escape(w[:5])}", line, flags=re.IGNORECASE) for w in words)

    @staticmethod
    def _get_verbatim_candidates(chunk: Dict[str, Any]) -> List[str]:
        candidates = chunk.get("verbatim_lines") or chunk.get("keynotes") or []
        cleaned: List[str] = []
        seen = set()
        for line in candidates:
            s = LocalGroundedGenerator._clean_whitespace(line)
            if 8 <= len(s) <= 700 and s.lower() not in seen:
                seen.add(s.lower())
                cleaned.append(s)
        return cleaned

    def build_direct_line_mcqs_for_chunk(
        self,
        chunk: Dict[str, Any],
        other_remedies: List[str],
        target_folder: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Create a pure verbatim book-line MCQ for EVERY valid line in this chunk."""
        results: List[Dict[str, Any]] = []
        remedy = chunk.get("remedy", "General Materia Medica")
        if remedy in ("General Materia Medica", "Repertorial Index") or len(other_remedies) < 3:
            return results

        category = chunk.get("category", "Materia Medica")
        chapter = chunk.get("chapter", "Materia Medica")
        page_number = chunk.get("page_number", 1)
        section_heading = chunk.get("section_heading") or category
        chunk_folders: List[str] = chunk.get("folders") or [chunk.get("folder") or "Generalities"]
        primary_folder = (
            target_folder if target_folder and target_folder in chunk_folders else chunk_folders[0]
        )

        lines = self._get_verbatim_candidates(chunk)
        for line in lines:
            if self._contains_remedy_name(line, remedy):
                continue

            distractors = self._pick_distinct(other_remedies, exclude={remedy.lower()}, count=3)
            if len(distractors) != 3:
                continue

            diff = "easy" if len(line) < 90 else ("hard" if len(line) > 220 else "medium")
            results.append(
                self._build_mcq(
                    question=line,
                    correct_text=remedy,
                    distractors=distractors,
                    remedy=remedy,
                    chapter=chapter,
                    category=primary_folder,
                    folder=primary_folder,
                    folders=chunk_folders,
                    section_heading=section_heading,
                    difficulty=diff,
                    question_type="direct_line",
                    page_number=page_number,
                    evidence_quote=line,
                    explanation=(
                        f"Allen's Keynotes (Page {page_number}, {remedy} — {section_heading}) prints verbatim: "
                        f"\"{line}\". The other choices ({', '.join(distractors)}) belong to other remedies."
                    ),
                )
            )
        return results

    def build_statement_wise_mcqs(
        self,
        remedy: str,
        lines_with_meta: List[Dict[str, Any]],
        other_remedies: List[str],
        folder: str,
    ) -> List[Dict[str, Any]]:
        """Pair exact verbatim lines from the same remedy into Statement I / Statement II MCQs."""
        results: List[Dict[str, Any]] = []
        if len(lines_with_meta) < 2 or len(other_remedies) < 3:
            return results

        # Pair consecutive distinct clean lines (0&1, 2&3, ...) so every line is covered once
        for idx in range(0, len(lines_with_meta) - 1, 2):
            m1 = lines_with_meta[idx]
            m2 = lines_with_meta[idx + 1]
            l1, l2 = m1["line"], m2["line"]
            if l1.lower() == l2.lower():
                continue

            distractors = self._pick_distinct(other_remedies, exclude={remedy.lower()}, count=3)
            if len(distractors) != 3:
                continue

            q_text = f"Statement I: {l1}\nStatement II: {l2}"
            pages = sorted({m1["page_number"], m2["page_number"]})
            page_str = ", ".join(str(p) for p in pages)
            results.append(
                self._build_mcq(
                    question=q_text,
                    correct_text=remedy,
                    distractors=distractors,
                    remedy=remedy,
                    chapter=m1.get("chapter", f"Materia Medica - {remedy}"),
                    category=folder,
                    folder=folder,
                    folders=[folder],
                    section_heading=m1.get("section_heading", folder),
                    difficulty="medium",
                    question_type="statement_wise",
                    page_number=m1["page_number"],
                    evidence_quote=l1,
                    explanation=(
                        f"Both Statement I (Page {m1['page_number']}) and Statement II (Page {m2['page_number']}) "
                        f"are exact lines from {remedy} in Allen's Keynotes (pp. {page_str})."
                    ),
                    structured_data={
                        "format": "statement_wise",
                        "statements": [l1, l2],
                    },
                )
            )
        return results

    def build_match_column_mcqs(
        self,
        items: List[Dict[str, Any]],
        folder: str,
    ) -> List[Dict[str, Any]]:
        """
        Group sets of 4 distinct remedies & exact verbatim lines into Match the Column MCQs.
        Each item has: {remedy, line, page_number, chapter, section_heading}
        """
        results: List[Dict[str, Any]] = []
        if len(items) < 4:
            return results

        # Build non-overlapping groups of 4 distinct remedies
        used_idx = set()
        pool = list(items)
        random.shuffle(pool)

        pos = 0
        while pos + 4 <= len(pool):
            group: List[Dict[str, Any]] = []
            group_rems = set()
            while pos < len(pool) and len(group) < 4:
                cand = pool[pos]
                pos += 1
                if cand["remedy"] not in group_rems and pos not in used_idx:
                    group.append(cand)
                    group_rems.add(cand["remedy"])
                    used_idx.add(pos)

            if len(group) < 4:
                break

            # Left = 1..4 exact book lines; Right = shuffled (a..d) medicine names
            right_indices = [0, 1, 2, 3]
            random.shuffle(right_indices)
            letters_right = ("a", "b", "c", "d")
            correct_pairs = []
            right_col = []
            for r_slot, orig_idx in enumerate(right_indices):
                right_col.append({"key": letters_right[r_slot], "remedy": group[orig_idx]["remedy"]})

            # Build mapping from 1..4 -> correct letter (a..d)
            orig_to_letter = {orig_idx: letters_right[r_slot] for r_slot, orig_idx in enumerate(right_indices)}
            correct_map = [f"{i + 1}-{orig_to_letter[i]}" for i in range(4)]
            correct_code = ", ".join(correct_map)

            # Generate 3 distinct wrong permutations
            distractor_codes: List[str] = []
            seen_codes = {correct_code}
            attempts = 0
            while len(distractor_codes) < 3 and attempts < 30:
                attempts += 1
                perm = ["a", "b", "c", "d"]
                random.shuffle(perm)
                code = ", ".join(f"{i + 1}-{perm[i]}" for i in range(4))
                if code not in seen_codes:
                    seen_codes.add(code)
                    distractor_codes.append(code)

            if len(distractor_codes) < 3:
                continue

            left_text = "\n".join(f"{i + 1}. {group[i]['line']}" for i in range(4))
            right_text = "\n".join(f"{rc['key']}. {rc['remedy']}" for rc in right_col)
            q_text = f"Column I\n{left_text}\n\nColumn II\n{right_text}"

            explain_parts = [
                f"{i + 1}-{orig_to_letter[i]}: {group[i]['remedy']} (Page {group[i]['page_number']}) — \"{group[i]['line']}\""
                for i in range(4)
            ]

            results.append(
                self._build_mcq(
                    question=q_text,
                    correct_text=correct_code,
                    distractors=distractor_codes,
                    remedy=", ".join(g["remedy"] for g in group),
                    chapter=group[0].get("chapter", folder),
                    category=folder,
                    folder=folder,
                    folders=[folder],
                    section_heading=group[0].get("section_heading", folder),
                    difficulty="hard",
                    question_type="match_column",
                    page_number=group[0]["page_number"],
                    evidence_quote=group[0]["line"],
                    explanation="Exact Allen's Keynotes matching: " + " | ".join(explain_parts),
                    structured_data={
                        "format": "match_column",
                        "left": [{"key": str(i + 1), "text": group[i]["line"]} for i in range(4)],
                        "right": [{"key": rc["key"], "text": rc["remedy"]} for rc in right_col],
                    },
                )
            )
        return results

    def generate_from_chunk(
        self,
        chunk: Dict[str, Any],
        peer_chunks: List[Dict[str, Any]],
        difficulty: str = "medium",
        variant_index: int = 0,
        target_folder: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Backwards-compatible per-chunk generation producing direct verbatim lines."""
        other_remedies: List[str] = []
        remedy = chunk.get("remedy", "")
        for peer in peer_chunks:
            p_rem = peer.get("remedy", "")
            if p_rem and p_rem != remedy and p_rem not in ("General Materia Medica", "Repertorial Index"):
                if p_rem not in other_remedies:
                    other_remedies.append(p_rem)
        return self.build_direct_line_mcqs_for_chunk(
            chunk=chunk,
            other_remedies=other_remedies,
            target_folder=target_folder,
        )

    @staticmethod
    def _pick_distinct(candidates: List[str], exclude: set, count: int) -> List[str]:
        pool = list(candidates)
        random.shuffle(pool)
        picked: List[str] = []
        seen = set(exclude)
        for item in pool:
            norm = re.sub(r"\s+", " ", item.strip().lower())
            if norm and norm not in seen:
                seen.add(norm)
                picked.append(item.strip())
            if len(picked) == count:
                break
        return picked

    @staticmethod
    def _build_mcq(
        question: str,
        correct_text: str,
        distractors: List[str],
        remedy: str,
        chapter: str,
        category: str,
        folder: str,
        folders: List[str],
        section_heading: str,
        difficulty: str,
        question_type: str,
        page_number: int,
        evidence_quote: str,
        explanation: str,
        structured_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        choices = [
            {"text": correct_text, "is_correct": True},
            {"text": distractors[0], "is_correct": False},
            {"text": distractors[1], "is_correct": False},
            {"text": distractors[2], "is_correct": False},
        ]
        random.shuffle(choices)
        letters = ("A", "B", "C", "D")
        options: Dict[str, str] = {}
        correct_option = "A"
        for letter, item in zip(letters, choices):
            options[letter] = item["text"]
            if item["is_correct"]:
                correct_option = letter

        return {
            "question": question,
            "options": options,
            "correct_option": correct_option,
            "explanation": explanation,
            "difficulty": difficulty,
            "question_type": question_type,
            "topic": folder or category,
            "category": category,
            "folder": folder,
            "folders": folders,
            "section_heading": section_heading,
            "book_line": evidence_quote,
            "chapter": chapter,
            "remedy": remedy,
            "page_number": page_number,
            "evidence_quote": evidence_quote,
            "structured_data": structured_data,
            "generation_source": "local_grounded",
        }
