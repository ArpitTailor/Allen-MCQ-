import hashlib
import re
from typing import Any, Dict, List, Optional, Tuple


BOILERPLATE_MARKERS = (
    "all rights reserved",
    "isbn",
    "b. jain publishers",
    "published by",
    "printed in india",
    "printed at",
    "first edition",
    "reprint edition",
    "no part of this publication",
    "copyright",
    "laser typeset",
    "publishers (p) ltd",
    "foreword to the",
    "preface to the",
    "editor’s note",
    "editor's note",
    "publisher’s note",
    "publisher's note",
    "acknowledgements",
    "dedicated to",
    "national homoeopathic medical college",
    "some more important remedies",
)

TOC_LINE_PATTERN = re.compile(r"^.{3,60}\.{3,}\s*\d+\s*$")

REMEDY_HEADER_PATTERN = re.compile(
    r"^(?:[A-Z][A-Z\s\-\.\'\u2019\u2013\u2014\*0-9]{2,55})(?:\s*\([A-Za-z0-9\s,\.\-\'\u2019\u201c\u201d\"]{2,45}\))?$"
)

NON_REMEDY_ALLCAPS = {
    "PREFACE",
    "FOREWORD",
    "INTRODUCTION",
    "CONTENTS",
    "TABLE OF CONTENTS",
    "INDEX",
    "MATERIA MEDICA",
    "CONSTITUTION",
    "MENTAL GENERALS",
    "PHYSICAL GENERALS",
    "MODALITIES",
    "MOTDALITIES",
    "RELATIONS",
    "RELATION",
    "RELATIONSHIP",
    "AGGRAVATION",
    "AMELIORATION",
    "MIND",
    "ANGER",
    "COMPANY",
    "VERTIGO",
    "HEAD",
    "EYE",
    "EYES",
    "VISION",
    "EAR",
    "EARS",
    "HEARING",
    "NOSE",
    "FACE",
    "MOUTH",
    "TEETH",
    "THROAT",
    "STOMACH",
    "ABDOMEN",
    "RECTUM",
    "STOOL",
    "URINE",
    "GENITALIA",
    "LARYNX",
    "RESPIRATION",
    "COUGH",
    "EXPECTORATION",
    "RESPIRATORY",
    "CHEST",
    "HEART",
    "BACK",
    "EXTREMITIES",
    "SLEEP",
    "CHILL",
    "FEVER",
    "PERSPIRATION",
    "SKIN",
    "WEAKNESS",
    "GENERALITIES",
    "COMPARE",
    "ANTIDOTE",
    "COMPLEMENTARY",
    "ALLEN'S KEYNOTES",
    "KEYNOTES AND CHARACTERISTICS",
    "REPERTORIAL INDEX",
    "THE BOWEL NOSODES",
    "PREGNANCY, PARTURITION, LACTATION",
    "NOTE ON NOMENCLATURE",
    "INDICATIONS FOR THE USE OF THE BOWEL NOSODES IN DISEASE",
    "SOME MORE IMPORTANT REMEDIES",
}

BOWEL_NOSODE_TERMS = (
    "bowel nosode",
    "bowel nosodes",
    "morgan pure",
    "morgan gaertner",
    "gaertner bach",
    "dysentery co",
    "sycotic co",
    "proteus",
    "bacillus no. 7",
    "bacillus no. 10",
    "mutabile",
    "faecalis",
    "paterson",
)

ORGAN_SECTION_HEADINGS = {
    "mind": "Mental Generals",
    "mental": "Mental Generals",
    "mental generals": "Mental Generals",
    "mental genenerals": "Mental Generals",
    "constitution": "Physical Generals",
    "temperament": "Physical Generals",
    "generalities": "Physical Generals",
    "generals": "Physical Generals",
    "physical generals": "Physical Generals",
    "appetite": "Physical Generals",
    "thirst": "Physical Generals",
    "sleep": "Physical Generals",
    "fever": "Physical Generals",
    "chill": "Physical Generals",
    "sweat": "Physical Generals",
    "skin": "Physical Generals",
    "modalities": "Modalities",
    "motdalities": "Modalities",
    "aggravation": "Modalities",
    "amelioration": "Modalities",
    "relation": "Comparisons and Relations",
    "relations": "Comparisons and Relations",
    "relationship": "Comparisons and Relations",
    "compare": "Comparisons and Relations",
    "complementary": "Comparisons and Relations",
    "antidote": "Comparisons and Relations",
    "antidotes": "Comparisons and Relations",
    "follows well": "Comparisons and Relations",
    "inimical": "Comparisons and Relations",
    "head": "Individual Remedies",
    "outer head": "Individual Remedies",
    "sensorium": "Individual Remedies",
    "eyes": "Individual Remedies",
    "ears": "Individual Remedies",
    "nose": "Individual Remedies",
    "face": "Individual Remedies",
    "mouth": "Individual Remedies",
    "teeth": "Individual Remedies",
    "throat": "Individual Remedies",
    "throat and respiratory system": "Individual Remedies",
    "stomach": "Individual Remedies",
    "gastro-intestinal system": "Individual Remedies",
    "digestive system": "Individual Remedies",
    "abdomen": "Individual Remedies",
    "rectum": "Individual Remedies",
    "stool": "Individual Remedies",
    "stool and anus": "Individual Remedies",
    "stool and rectum": "Individual Remedies",
    "urinary": "Individual Remedies",
    "urinary system": "Individual Remedies",
    "genito-urinary system": "Individual Remedies",
    "female": "Individual Remedies",
    "female reproductive system": "Individual Remedies",
    "male": "Individual Remedies",
    "male reproductive system": "Individual Remedies",
    "respiratory": "Individual Remedies",
    "respiratory system": "Individual Remedies",
    "chest": "Individual Remedies",
    "heart": "Individual Remedies",
    "cardio-vascular system": "Individual Remedies",
    "circulatory": "Individual Remedies",
    "neck": "Individual Remedies",
    "neck and back": "Individual Remedies",
    "back": "Individual Remedies",
    "back and extremities": "Individual Remedies",
    "extremities": "Individual Remedies",
    "upper limbs": "Individual Remedies",
    "lower limbs": "Individual Remedies",
    "limbs in general": "Individual Remedies",
    "nervous system": "Individual Remedies",
    "injuries": "Individual Remedies",
}

SECTION_TO_FOLDER: Dict[str, str] = {
    "family name": "Family Name",
    "constitution": "Constitution",
    "temperament": "Constitution",
    "mind": "Mind",
    "mental": "Mind",
    "mental generals": "Mind",
    "mental genenerals": "Mind",
    "physical generals": "Physical General",
    "appetite": "Physical General",
    "thirst": "Physical General",
    "sleep": "Physical General",
    "fever": "Physical General",
    "chill": "Physical General",
    "sweat": "Physical General",
    "stomach": "Abdomen",
    "gastro-intestinal system": "Abdomen",
    "digestive system": "Abdomen",
    "abdomen": "Abdomen",
    "rectum": "Abdomen",
    "stool": "Abdomen",
    "stool and anus": "Abdomen",
    "stool and rectum": "Abdomen",
    "male": "Male",
    "male reproductive system": "Male",
    "female": "Female",
    "female reproductive system": "Female",
    "pregnancy, parturition, lactation": "Female",
    "generalities": "Generalities",
    "generals": "Generalities",
    "modalities": "Generalities",
    "motdalities": "Generalities",
    "aggravation": "Generalities",
    "amelioration": "Generalities",
    "skin": "Generalities",
    "respiratory": "Generalities",
    "respiratory system": "Generalities",
    "throat and respiratory system": "Generalities",
    "chest": "Generalities",
    "larynx": "Generalities",
    "cough": "Generalities",
    "respiration": "Generalities",
    "expectoration": "Generalities",
    "mouth": "Generalities",
    "teeth": "Generalities",
    "throat": "Generalities",
    "heart": "Generalities",
    "cardio-vascular system": "Generalities",
    "circulatory": "Generalities",
    "neck": "Generalities",
    "neck and back": "Generalities",
    "back": "Generalities",
    "back and extremities": "Generalities",
    "extremities": "Generalities",
    "upper limbs": "Generalities",
    "lower limbs": "Generalities",
    "limbs in general": "Generalities",
    "head": "Generalities",
    "outer head": "Generalities",
    "sensorium": "Generalities",
    "eyes": "Generalities",
    "ears": "Generalities",
    "nose": "Generalities",
    "face": "Generalities",
    "urinary": "Generalities",
    "urinary system": "Generalities",
    "genito-urinary system": "Generalities",
    "nervous system": "Generalities",
    "injuries": "Generalities",
    "relation": "Relation",
    "relations": "Relation",
    "relationship": "Relation",
    "compare": "Relation",
    "complementary": "Relation",
    "follows well": "Relation",
    "antidote": "Relation",
    "antidotes": "Relation",
    "inimical": "Relation",
}


class AllensKnowledgeParser:
    """Parses pages of Allen's Keynotes into structured, categorized knowledge chunks."""

    def __init__(self) -> None:
        self.current_remedy: str = "General Materia Medica"
        self.current_chapter: str = "Materia Medica"
        self.in_bowel_nosodes: bool = False
        self.in_repertory: bool = False

    def reset_state(self) -> None:
        self.current_remedy = "General Materia Medica"
        self.current_chapter = "Materia Medica"
        self.in_bowel_nosodes = False
        self.in_repertory = False

    @staticmethod
    def clean_text(raw_text: str) -> str:
        text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def is_excluded_page(self, cleaned_text: str, page_number: int) -> Tuple[bool, Optional[str]]:
        if not cleaned_text or len(cleaned_text) < 60:
            return True, "empty_or_too_short"

        lower = cleaned_text.lower()
        lines = [ln.strip() for ln in cleaned_text.splitlines() if ln.strip()]
        first_line_lower = lines[0].lower() if lines else ""

        # Section divider pages (e.g. "The MATERIA MEDICA Of SOME MORE IMPORTANT REMEDIES")
        if len(cleaned_text) < 130 and (
            "some more important remedies" in lower or "materia medica" in lower
        ):
            return True, "section_divider_page"

        # Publisher / copyright / front-matter / editorial introduction detection
        marker_hits = sum(1 for marker in BOILERPLATE_MARKERS if marker in lower)
        if marker_hits >= 2:
            return True, "publisher_or_copyright_frontmatter"
        if marker_hits >= 1 and len(cleaned_text) < 1600 and (
            page_number <= 15
            or first_line_lower.startswith("preface")
            or first_line_lower in ("editor’s note", "editor's note", "publisher’s note", "publisher's note", "introduction")
            or "kent’s repertory" in lower
            or "kent's repertory" in lower
        ):
            return True, "editorial_or_frontmatter"
        if page_number <= 12 and ("preface" in first_line_lower or "allen" in lower and len(cleaned_text) < 1400):
            return True, "frontmatter_preface"

        # Table of contents detection (dotted leaders or clean non-dotted remedy index list)
        if lines:
            toc_lines = sum(1 for ln in lines if TOC_LINE_PATTERN.match(ln))
            if toc_lines >= 4 and toc_lines / len(lines) > 0.35:
                return True, "table_of_contents"

            short_plain_lines = sum(
                1
                for ln in lines
                if len(ln) <= 45 and not ln.startswith("•") and ":" not in ln and "—" not in ln and ";" not in ln
            )
            if (
                len(lines) >= 12
                and short_plain_lines / len(lines) >= 0.85
                and (first_line_lower == "contents" or page_number <= 22)
            ):
                return True, "table_of_contents"

        return False, None

    def _detect_major_section(self, cleaned_text: str) -> None:
        lower = cleaned_text.lower()
        lines = [ln.strip() for ln in cleaned_text.splitlines() if ln.strip()]
        first_lines = " ".join(lines[:6]).lower()

        if "repertorial index" in first_lines or "repertory" in first_lines or "clinical repertory" in first_lines:
            self.in_repertory = True
            self.in_bowel_nosodes = False
            self.current_chapter = "Repertorial Index"
            self.current_remedy = "Repertorial Index"
            return

        # Repertorial Index rubric format: bullet rubrics paired with "- Ars., Bry., Nux.v."
        bullet_count = sum(1 for ln in lines if ln.startswith("•"))
        remedy_dash_count = sum(
            1 for ln in lines if " - " in ln and re.search(r"[A-Z][a-z]{1,6}\.", ln)
        )
        if bullet_count >= 3 and remedy_dash_count >= 2:
            self.in_repertory = True
            self.in_bowel_nosodes = False
            self.current_chapter = "Repertorial Index"
            self.current_remedy = "Repertorial Index"
            return

        if "the bowel nosodes" in first_lines or "bowel nosode" in first_lines or any(
            term in first_lines for term in ("morgan pure", "gaertner", "sycotic co", "dysentery co", "bacillus no.", "bacillus morgan")
        ):
            self.in_bowel_nosodes = True
            self.in_repertory = False
            self.current_chapter = "Bowel Nosodes"
            return

        # Legacy heuristic: `Rubric: Remedy, Remedy`
        rubric_lines = [
            ln
            for ln in lines
            if ":" in ln and len(ln.split(":", 1)[0]) < 55 and re.search(r"\b[A-Z][a-z]{2,}\.", ln)
        ]
        if len(rubric_lines) >= 6:
            self.in_repertory = True
            self.in_bowel_nosodes = False
            self.current_chapter = "Repertorial Index"
            self.current_remedy = "Repertorial Index"

    def _extract_remedy_from_line(self, line: str) -> Optional[str]:
        stripped = line.strip(" .:-—*")
        # Remove trailing footnote numbers like LYSSINUM1
        stripped = re.sub(r"([A-Za-z])\d+$", r"\1", stripped).strip()
        if len(stripped) < 4 or len(stripped) > 75:
            return None
        upper_part = stripped.split("(")[0].strip()
        if upper_part in NON_REMEDY_ALLCAPS or stripped.upper() in NON_REMEDY_ALLCAPS:
            return None
        if upper_part.isdigit():
            return None
        if any(bad in upper_part for bad in ("BOWEL NOSODES", "BIOCHEMISTRY OF THE BOWEL", "PREFACE", "EDITION")):
            return None
        # Reject split chemical formula element lines like "C H A O", "C H O NO", "K O CO"
        words = [w.strip(".,;:") for w in upper_part.split() if w.strip(".,;:")]
        if sum(1 for w in words if len(w) <= 2) >= 2:
            return None
        if REMEDY_HEADER_PATTERN.match(stripped) and sum(c.isalpha() for c in upper_part) >= 4:
            if sum(c.isdigit() for c in stripped) > 2:
                return None
            return stripped.title()
        return None

    @staticmethod
    def _extract_modalities(text: str) -> Dict[str, List[str]]:
        aggravation: List[str] = []
        amelioration: List[str] = []

        agg_matches = re.findall(
            r"(?:Aggravation|Worse|<)\s*[:\-—]?\s*([^\n\.]{5,240})",
            text,
            flags=re.IGNORECASE,
        )
        amel_matches = re.findall(
            r"(?:Amelioration|Better|>)\s*[:\-—]?\s*([^\n\.]{5,240})",
            text,
            flags=re.IGNORECASE,
        )
        for item in agg_matches:
            cleaned = item.strip(" .;:-")
            if cleaned:
                aggravation.append(cleaned)
        for item in amel_matches:
            cleaned = item.strip(" .;:-")
            if cleaned:
                amelioration.append(cleaned)
        return {"aggravation": aggravation[:6], "amelioration": amelioration[:6]}

    @staticmethod
    def _extract_relations(text: str) -> Dict[str, List[str]]:
        relations: Dict[str, List[str]] = {
            "compare": [],
            "complementary": [],
            "antidote": [],
            "follows_well": [],
            "inimical": [],
        }
        patterns = {
            "compare": r"(?:Compare|Similar)\s*[:\-—]?\s*([^\n]{3,280})",
            "complementary": r"(?:Complementary)\s*[:\-—]?\s*([^\n]{3,240})",
            "antidote": r"(?:Antidote[s]?)\s*(?:to|for)?\s*[:\-—]?\s*([^\n]{3,240})",
            "follows_well": r"(?:Follows well|Followed well by)\s*[:\-—]?\s*([^\n]{3,240})",
            "inimical": r"(?:Inimical)\s*(?:to)?\s*[:\-—]?\s*([^\n]{3,240})",
        }
        for key, pat in patterns.items():
            for match in re.findall(pat, text, flags=re.IGNORECASE):
                cleaned = match.strip(" .;:-")
                if cleaned:
                    relations[key].append(cleaned)
        return relations

    @staticmethod
    def _extract_verbatim_lines(text: str, section_heading: Optional[str] = None) -> List[str]:
        """
        Extract complete, unaltered ('as-it-is') lines from Allen's Keynotes.
        Joins only hard line-wraps inside a single bullet point (• ...) so every sentence
        remains word-for-word identical to the textbook without truncation.
        """
        raw_lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if not raw_lines:
            return []

        if (section_heading or "").lower() == "family name":
            # Keep natural order / source lines verbatim without broken subscript digit lines
            clean_parts = []
            for ln in raw_lines:
                if re.fullmatch(r"[\d\s\.\-,]+", ln):
                    continue
                words = [w.strip(".,;:") for w in ln.split() if w.strip(".,;:")]
                if words and sum(1 for w in words if len(w) <= 2) >= 2 and all(w.isalpha() for w in words):
                    continue
                clean_parts.append(ln)
            joined = " — ".join(clean_parts)
            return [joined] if joined else []

        verbatim: List[str] = []
        current_buf: List[str] = []

        def flush_buf() -> None:
            if not current_buf:
                return
            combined = ""
            for part in current_buf:
                if not combined:
                    combined = part
                elif combined.endswith("-") and not combined.endswith(" -"):
                    # Keep hyphenated terms joined cleanly across column wraps like "Nat-\nm."
                    combined = combined + part
                else:
                    combined = combined + " " + part
            combined = combined.strip()
            if len(combined) >= 22 and combined.lower() not in ORGAN_SECTION_HEADINGS:
                verbatim.append(combined)

        has_bullets = any(ln.startswith("•") or ln.startswith("-") for ln in raw_lines)
        for ln in raw_lines:
            # Skip standalone section header line itself
            if ln.strip(" .:-—").lower() in ORGAN_SECTION_HEADINGS:
                continue
            if ln.startswith("•"):
                flush_buf()
                current_buf = [ln.lstrip("• ").strip()]
            elif has_bullets and current_buf:
                current_buf.append(ln)
            else:
                if current_buf:
                    flush_buf()
                    current_buf = []
                # Keep unbulleted complete sentences intact
                if len(ln) >= 25:
                    current_buf = [ln]

        flush_buf()
        return verbatim

    @staticmethod
    def _extract_keynotes(text: str) -> List[str]:
        # Prefer full bullet lines first so exact book lines are preserved intact
        verbatim = AllensKnowledgeParser._extract_verbatim_lines(text)
        if verbatim:
            return verbatim[:8]
        sentences = re.split(r"(?<=[\.\!\?])\s+|\n+", text)
        keynotes: List[str] = []
        for sent in sentences:
            s = sent.strip()
            if 28 <= len(s) <= 450 and not s.lower().startswith(("page ", "figure ", "chapter ")):
                keynotes.append(s)
            if len(keynotes) >= 8:
                break
        return keynotes

    def _classify_folders(
        self,
        chunk_text: str,
        section_heading: Optional[str],
        modalities: Dict[str, List[str]],
        relations: Dict[str, List[str]],
    ) -> List[str]:
        folders: List[str] = []
        lower = chunk_text.lower()
        norm_head = (section_heading or "").lower().strip(" .:-—")

        mapped = SECTION_TO_FOLDER.get(norm_head)
        if mapped and mapped not in folders:
            folders.append(mapped)

        if any(relations.values()) or any(
            kw in lower for kw in ("complementary", "follows well", "followed well", "antidote", "inimical", "compare:", "similar:")
        ):
            if "Relation" not in folders:
                folders.append("Relation")

        if not folders:
            if self.in_repertory:
                if any(kw in lower for kw in ("anger", "mind", "fear", "anxiety", "weeping", "delusion")):
                    folders.append("Mind")
                elif any(kw in lower for kw in ("stomach", "abdomen", "stool", "rectum", "diarrhea", "constipation")):
                    folders.append("Abdomen")
                elif any(kw in lower for kw in ("menses", "uterus", "leucorrhea", "pregnancy", "ovary")):
                    folders.append("Female")
                elif any(kw in lower for kw in ("testicle", "spermatic", "erection", "prostate")):
                    folders.append("Male")
                else:
                    folders.append("Generalities")
            elif any(kw in lower for kw in ("mind", "mental", "anxiety", "delirium", "weeping", "irritable", "jealousy", "fear of death")):
                folders.append("Mind")
            elif any(kw in lower for kw in ("constitution", "temperament", "pale, lean", "strumous", "psoric")):
                folders.append("Constitution")
            elif any(kw in lower for kw in ("menses", "uterus", "leucorrhea", "pregnancy", "lactation", "ovary")):
                folders.append("Female")
            elif any(kw in lower for kw in ("testicle", "scrotum", "penis", "prostate", "seminal")):
                folders.append("Male")
            elif any(kw in lower for kw in ("stomach", "abdomen", "stool", "rectum", "diarrhea", "constipation", "nausea", "vomiting", "liver")):
                folders.append("Abdomen")
            elif any(kw in lower for kw in ("thirst", "appetite", "craving", "aversion", "sleep", "fever", "chill", "perspiration")):
                folders.append("Physical General")
            else:
                folders.append("Generalities")

        return folders

    def _classify_chunk(
        self,
        chunk_text: str,
        section_heading: Optional[str],
        modalities: Dict[str, List[str]],
        relations: Dict[str, List[str]],
    ) -> str:
        lower = chunk_text.lower()
        if self.in_bowel_nosodes or any(term in lower for term in BOWEL_NOSODE_TERMS):
            return "Bowel Nosodes"
        if self.in_repertory:
            return "Repertorial Index"

        if section_heading:
            norm_head = section_heading.lower().strip(" .:-")
            if norm_head in ORGAN_SECTION_HEADINGS:
                return ORGAN_SECTION_HEADINGS[norm_head]

        if any(relations.values()) or any(
            kw in lower for kw in ("complementary:", "antidote:", "inimical", "compare:", "follows well")
        ):
            return "Comparisons and Relations"

        if modalities["aggravation"] or modalities["amelioration"] or "aggravation" in lower or "amelioration" in lower:
            return "Modalities"

        if any(
            kw in lower
            for kw in (
                "fear of death",
                "anxiety",
                "delirium",
                "restlessness",
                "weeping",
                "irritable",
                "memory",
                "mind:",
                "mental",
                "grief",
                "jealousy",
                "ailments from",
            )
        ):
            return "Mental Generals"

        if any(
            kw in lower
            for kw in (
                "chilly",
                "hot patient",
                "thirstless",
                "great thirst",
                "craving",
                "aversion",
                "perspiration",
                "constitution",
                "generalities",
                "sleep",
                "appetite",
                "prostration",
            )
        ):
            return "Physical Generals"

        if any(kw in lower for kw in ("characteristic", "keynote", "peculiar", "guiding", "sensation as if")):
            return "Keynote Symptoms"

        if self.current_remedy != "General Materia Medica":
            return "Individual Remedies"
        return "Materia Medica"

    def parse_page(
        self,
        document_id: str,
        page_number: int,
        raw_text: str,
        extraction_method: str,
    ) -> Dict[str, Any]:
        cleaned = self.clean_text(raw_text)
        excluded, reason = self.is_excluded_page(cleaned, page_number)
        if excluded:
            return {
                "excluded": True,
                "exclusion_reason": reason,
                "chunks": [],
            }

        self._detect_major_section(cleaned)
        lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]

        # Segment page lines by detected remedy headings and section headings
        segments: List[Dict[str, Any]] = []
        current_lines: List[str] = []
        current_section: Optional[str] = None

        def flush_segment() -> None:
            if not current_lines:
                return
            seg_text = "\n".join(current_lines).strip()
            min_len = 6 if current_section == "Family Name" else 45
            if len(seg_text) < min_len:
                return
            segments.append(
                {
                    "remedy": self.current_remedy,
                    "chapter": self.current_chapter,
                    "section_heading": current_section,
                    "text": seg_text,
                }
            )

        for idx, line in enumerate(lines):
            # Detect remedy heading on top/new section
            if not self.in_repertory:
                candidate_remedy = self._extract_remedy_from_line(line)
                if candidate_remedy:
                    flush_segment()
                    current_lines = []
                    current_section = "Family Name"
                    self.current_remedy = candidate_remedy
                    self.current_chapter = (
                        "Bowel Nosodes"
                        if self.in_bowel_nosodes
                        else f"Materia Medica - {candidate_remedy}"
                    )
                    # Do not mix the uppercase title with family name lines unless nothing follows
                    continue

            # Detect standalone or prefixed organ/topic subheadings
            standalone_head = line.strip(" .:-—").lower()
            if standalone_head in ORGAN_SECTION_HEADINGS:
                flush_segment()
                current_lines = [line]
                current_section = line.strip(" .:-—").title()
                continue

            heading_match = re.match(
                r"^([A-Za-z][A-Za-z\s\-]{2,32})(?:\.—|:\s*|-\s+)(.*)$",
                line,
            )
            if heading_match:
                head_word = heading_match.group(1).strip().lower()
                if head_word in ORGAN_SECTION_HEADINGS:
                    flush_segment()
                    current_lines = [line]
                    current_section = heading_match.group(1).strip().title()
                    continue

            # If we were capturing Family Name lines right under the remedy title and hit a bullet,
            # flush the Family Name header first before starting the symptom section.
            if current_section == "Family Name" and line.startswith("•"):
                flush_segment()
                current_lines = [line]
                current_section = "Overview"
                continue

            current_lines.append(line)
            next_is_bullet = (idx + 1 < len(lines) and lines[idx + 1].startswith("•"))
            if sum(len(x) for x in current_lines) >= 850 and (next_is_bullet or idx + 1 == len(lines)):
                flush_segment()
                current_lines = []

        flush_segment()

        chunks: List[Dict[str, Any]] = []
        for idx, seg in enumerate(segments):
            text = seg["text"]
            modalities = self._extract_modalities(text)
            relations = self._extract_relations(text)
            keynotes = self._extract_keynotes(text)
            verbatim_lines = self._extract_verbatim_lines(text, seg["section_heading"])
            category = self._classify_chunk(
                text, seg["section_heading"], modalities, relations
            )
            folders = self._classify_folders(
                text, seg["section_heading"], modalities, relations
            )
            primary_folder = folders[0]
            chunk_uid_seed = f"{document_id}:{page_number}:{idx}:{text[:80]}"
            chunk_id = hashlib.sha256(chunk_uid_seed.encode("utf-8")).hexdigest()[:24]
            chunks.append(
                {
                    "chunk_id": chunk_id,
                    "document_id": document_id,
                    "page_number": page_number,
                    "extraction_method": extraction_method,
                    "remedy": seg["remedy"],
                    "chapter": seg["chapter"],
                    "category": category,
                    "folder": primary_folder,
                    "folders": folders,
                    "section_heading": seg["section_heading"] or category,
                    "text": text,
                    "verbatim_lines": verbatim_lines,
                    "keynotes": keynotes,
                    "modalities": modalities,
                    "relations": relations,
                    "is_excluded": False,
                }
            )

        return {
            "excluded": False,
            "exclusion_reason": None,
            "chunks": chunks,
        }

