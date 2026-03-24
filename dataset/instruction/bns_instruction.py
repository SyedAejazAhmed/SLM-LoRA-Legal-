import json

# =========================
# Load JSON
# =========================
def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# =========================
# Chapter-based questions
# =========================
def generate_chapter_questions(chapter_name):
    return [
        {
            "query": f"What is the scope of the chapter {chapter_name} in BNS?",
            "answer": f"The chapter {chapter_name} of the Bharatiya Nyaya Sanhita defines the legal framework and principles governing the sections contained in this chapter."
        },
        {
            "query": f"What legal purpose does the chapter {chapter_name} serve in BNS?",
            "answer": f"This chapter establishes the foundational legal rules that must be applied while interpreting the sections under it."
        }
    ]

# =========================
# Section-based + form-based QA
# =========================
def generate_section_qa(section, chapter_name):
    content = section["content"].strip()

    return [
        # Explanation based
        {
            "query": f"Explain Section {section['section_no']} of BNS.",
            "explanation": f"Section {section['section_no']} belongs to the chapter '{chapter_name}' and lays down the legal provision stated below.",
            "description": content
        },
        # Applicability based
        {
            "query": f"When does Section {section['section_no']} apply?",
            "explanation": "This section applies in the circumstances described in the provision.",
            "description": content
        },
        # Form-based (VERY IMPORTANT)
        {
            "query": f"How should Section {section['section_no']} of BNS be applied in a case?",
            "explanation": "While deciding a case, the authority must apply this section strictly according to its wording and scope.",
            "description": content
        },
        {
            "query": f"What information is required under Section {section['section_no']} of BNS?",
            "explanation": "The facts required are those which satisfy the conditions laid down in this section.",
            "description": content
        }
    ]

# =========================
# Process BNS
# =========================
def process_bns(file_path):
    data = load_json(file_path)
    output = {}

    for chapter in data["chapters"]:
        chap_key = f"chapter_{chapter['chapter_no']}"

        output[chap_key] = {
            "chapter_name": chapter["chapter_name"],
            "chapter_questions": generate_chapter_questions(chapter["chapter_name"]),
            "sections": {}
        }

        for section in chapter["sections"]:
            if not section.get("content"):
                continue

            sec_key = f"section_{section['section_no']}"

            output[chap_key]["sections"][sec_key] = {
                "section_name": section["section_name"],
                "qa": generate_section_qa(section, chapter["chapter_name"])
            }

    return output


# =========================
# RUN
# =========================
bns_dataset = {
    "BNS": process_bns(r"c:\projects\legal slm\dataset\processed\BNS.json")
}

with open(r"c:\projects\legal slm\dataset\instruction\bns_instruction_dataset.json", "w", encoding="utf-8") as f:
    json.dump(bns_dataset, f, indent=2, ensure_ascii=False)

print("✅ BNS instruction dataset created successfully")
