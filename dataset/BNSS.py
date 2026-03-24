"""
BNSS Converter - Extract ALL content from PDF
This version focuses on getting complete content for all 531 sections
"""

import pdfplumber
import re
import json
from collections import defaultdict

def load_section_names():
    """Load section names from extracted JSON"""
    section_names = {}
    try:
        with open('bnss_all_section_names.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
            for sec_no_str, name in data.items():
                section_names[int(sec_no_str)] = name
    except FileNotFoundError:
        pass
    
    # Also load from structure file
    try:
        with open('BNSS_Complete_Structure.txt', 'r', encoding='utf-8') as f:
            for line in f:
                match = re.match(r'^\s*(\d{1,3})\.\s+(.+)$', line.strip())
                if match:
                    sec_no = int(match.group(1))
                    if sec_no not in section_names:
                        section_names[sec_no] = match.group(2).strip()
    except FileNotFoundError:
        pass
    
    print(f"✓ Loaded {len(section_names)} section names")
    return section_names

def extract_full_content_from_pdf():
    """Extract complete text from BNSS PDF"""
    print("📄 Extracting complete text from BNSS.pdf...")
    pdf_path = 'dataset/raw/BNSS.pdf'
    
    full_text = ""
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            if i % 50 == 0:
                print(f"   Page {i}/{len(pdf.pages)}...")
            text = page.extract_text()
            if text:
                full_text += text + "\n"
    
    print(f"✓ Extracted {len(full_text)} characters from PDF")
    return full_text

def extract_all_sections_aggressively(text):
    """Extract ALL sections using multiple strategies"""
    sections = {}
    lines = text.split('\n')
    
    print("🔍 Extracting sections with aggressive patterns...")
    
    # Strategy 1: Find ALL section markers (not just those with (1))
    for i, line in enumerate(lines):
        # Pattern: Start of line with section number
        # Matches: "1. ", "123. ", etc.
        match = re.match(r'^(\d{1,3})\.\s+', line.strip())
        if match:
            section_no = int(match.group(1))
            if 1 <= section_no <= 531:  # Valid BNSS section range
                # Extract content from this line onwards
                content_lines = [line]
                
                # Continue until next section or 200 lines
                for j in range(i + 1, min(i + 200, len(lines))):
                    next_line = lines[j]
                    # Stop if we hit another section number at start of line
                    if re.match(r'^(\d{1,3})\.\s+', next_line.strip()):
                        next_sec = int(re.match(r'^(\d{1,3})\.\s+', next_line.strip()).group(1))
                        if 1 <= next_sec <= 531:
                            break
                    content_lines.append(next_line)
                
                content = '\n'.join(content_lines).strip()
                
                # Only save if we don't have this section OR new content is longer
                if section_no not in sections or len(content) > len(sections[section_no]):
                    sections[section_no] = content
    
    # Strategy 2: Look for subsection patterns
    # Pattern: "123. (1)" - section with first subsection
    for i, line in enumerate(lines):
        match = re.search(r'(\d{1,3})\.\s*\(1\)', line)
        if match:
            section_no = int(match.group(1))
            if 1 <= section_no <= 531:
                # Get surrounding context (before and after)
                start_idx = max(0, i - 5)
                end_idx = min(len(lines), i + 150)
                
                # Find next section
                for j in range(i + 1, end_idx):
                    if re.search(r'(\d{1,3})\.\s*\(1\)', lines[j]):
                        end_idx = j
                        break
                
                content = '\n'.join(lines[start_idx:end_idx]).strip()
                
                # Only update if longer or doesn't exist
                if section_no not in sections or len(content) > len(sections.get(section_no, '')):
                    sections[section_no] = content
    
    # Strategy 3: Chapter markers help identify sections
    for i, line in enumerate(lines):
        if re.match(r'^CHAPTER\s+[IVXLCDM]+', line.strip()):
            # Look ahead for sections in this chapter
            for j in range(i + 1, min(i + 100, len(lines))):
                match = re.match(r'^(\d{1,3})\.\s+', lines[j].strip())
                if match:
                    section_no = int(match.group(1))
                    if 1 <= section_no <= 531 and section_no not in sections:
                        # Extract this section
                        content_lines = []
                        for k in range(j, min(j + 150, len(lines))):
                            if k > j and re.match(r'^(\d{1,3})\.\s+', lines[k].strip()):
                                break
                            content_lines.append(lines[k])
                        sections[section_no] = '\n'.join(content_lines).strip()
    
    print(f"✓ Extracted content for {len(sections)} sections")
    
    # Show coverage by checking which sections are missing
    missing = [i for i in range(1, 532) if i not in sections]
    if missing:
        print(f"⚠️  Missing {len(missing)} sections: {missing[:20]}..." if len(missing) > 20 else f"⚠️  Missing {len(missing)} sections: {missing}")
    
    return sections

def build_complete_structure(section_names, section_content):
    """Build BNSS with all content"""
    
    chapters_def = [
        (1, "PRELIMINARY", 1, 5),
        (2, "CONSTITUTION OF CRIMINAL COURTS AND OFFICES", 6, 20),
        (3, "POWERS OF COURTS", 21, 29),
        (4, "POWERS OF SUPERIOR OFFICERS OF POLICE", 30, 34),
        (5, "ARREST OF PERSONS", 35, 61),
        (6, "PROCESSES TO COMPEL APPEARANCE", 62, 96),
        (7, "PROCESSES TO COMPEL PRODUCTION OF THINGS", 97, 119),
        (8, "SEARCH AND SEIZURE", 120, 149),
        (9, "SECURITY FOR KEEPING THE PEACE AND MAINTENANCE OF PUBLIC ORDER", 150, 162),
        (10, "INFORMATION TO THE POLICE AND THEIR POWERS TO INVESTIGATE", 163, 177),
        (11, "JURISDICTION OF THE CRIMINAL COURTS IN INQUIRIES AND TRIALS", 178, 229),
        (12, "CONDITIONS REQUISITE FOR INITIATION OF PROCEEDINGS", 230, 257),
        (13, "PROCESS TO COMPEL APPEARANCE", 258, 266),
        (14, "PROCESSES TO COMPEL PRODUCTION OF THINGS AND TO SEARCH", 267, 273),
        (15, "PREVENTIVE ACTION OF THE POLICE", 274, 289),
        (16, "INFORMATION TO MAGISTRATES", 290, 309),
        (17, "MAINTENANCE OF WIVES, CHILDREN AND PARENTS", 310, 352),
        (18, "GENERAL PROVISIONS AS TO INQUIRIES AND TRIALS", 353, 389),
        (19, "TRIAL BEFORE COURT OF SESSION", 390, 403),
        (20, "TRIAL OF WARRANT-CASES BY MAGISTRATES", 404, 430),
        (21, "TRIAL OF SUMMONS-CASES BY MAGISTRATES AND SUMMARY TRIALS", 431, 531)
    ]
    
    chapters = []
    for ch_no, ch_name, start, end in chapters_def:
        sections = []
        for sec_no in range(start, end + 1):
            section = {
                "section_no": sec_no,
                "section_name": section_names.get(sec_no, f"Section {sec_no}"),
                "content": section_content.get(sec_no, "")
            }
            sections.append(section)
        
        chapters.append({
            "chapter_no": ch_no,
            "chapter_name": ch_name,
            "sections": sections
        })
    
    return chapters

def extract_forms_from_pdf():
    """Extract all forms from BNSS PDF (pages 190-249)"""
    print("📋 Extracting forms from BNSS PDF...")
    pdf_path = 'dataset/raw/BNSS.pdf'
    
    forms = []
    
    with pdfplumber.open(pdf_path) as pdf:
        # Forms are in pages 190-249
        for page_no in range(190, len(pdf.pages) + 1):
            page = pdf.pages[page_no - 1]
            text = page.extract_text()
            
            if not text:
                continue
            
            # Look for FORM No. pattern
            form_matches = list(re.finditer(r'FORM\s+No\.?\s*(\d+)', text, re.IGNORECASE))
            
            for match in form_matches:
                form_no = match.group(1)
                
                # Get the form title (usually on next line)
                start_pos = match.end()
                remaining_text = text[start_pos:start_pos + 500]
                
                # Extract title (first line after FORM No.)
                title_match = re.search(r'\n([A-Z][^\n]+)', remaining_text)
                title = title_match.group(1).strip() if title_match else ""
                
                # Get content after form number
                content_start = match.start()
                content = text[content_start:]
                
                # Find next form to know where to stop
                next_form = re.search(r'FORM\s+No\.?\s*\d+', content[50:], re.IGNORECASE)
                if next_form:
                    content = content[:50 + next_form.start()]
                
                forms.append({
                    "form_no": form_no,
                    "title": title,
                    "content": content.strip()
                })
    
    # Remove duplicates
    unique_forms = []
    seen_form_nos = set()
    
    for form in forms:
        if form['form_no'] not in seen_form_nos:
            unique_forms.append(form)
            seen_form_nos.add(form['form_no'])
    
    print(f"✓ Extracted {len(unique_forms)} forms")
    return unique_forms

def main():
    print("="*70)
    print("BNSS COMPLETE CONTENT EXTRACTOR")
    print("="*70)
    print()
    
    # Step 1: Load section names
    section_names = load_section_names()
    print()
    
    # Step 2: Extract full PDF text
    full_text = extract_full_content_from_pdf()
    print()
    
    # Step 3: Extract ALL sections aggressively
    section_content = extract_all_sections_aggressively(full_text)
    print()
    
    # Step 4: Extract forms
    forms = extract_forms_from_pdf()
    print()
    
    # Step 5: Build structure
    print("🏗️  Building complete BNSS structure...")
    chapters = build_complete_structure(section_names, section_content)
    
    # Step 6: Save
    bnss_data = {
        "act": "Bharatiya Nagarik Suraksha Sanhita, 2023",
        "short_name": "BNSS",
        "chapters": chapters,
        "forms": forms
    }
    
    output_path = 'dataset/processed/BNSS.json'
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(bnss_data, f, indent=2, ensure_ascii=False)
    
    # Validation
    print("="*70)
    print("FINAL RESULTS")
    print("="*70)
    
    total_sections = 531
    sections_with_content = sum(1 for ch in chapters for s in ch['sections'] if s['content'])
    sections_with_names = sum(1 for ch in chapters for s in ch['sections'] 
                              if s['section_name'] and not s['section_name'].startswith('Section '))
    
    import os
    file_size = os.path.getsize(output_path) / 1024
    
    print(f"\n✅ Enhanced BNSS.json created!")
    print(f"\n📊 Statistics:")
    print(f"   • File size: {file_size:.2f} KB")
    print(f"   • Chapters: 21")
    print(f"   • Total sections: {total_sections}")
    print(f"   • Sections with names: {sections_with_names} ({sections_with_names*100/total_sections:.1f}%)")
    print(f"   • Sections with content: {sections_with_content} ({sections_with_content*100/total_sections:.1f}%)")
    print(f"   • Empty sections: {total_sections - sections_with_content} ({(total_sections - sections_with_content)*100/total_sections:.1f}%)")
    print(f"   • Forms extracted: {len(bnss_data['forms'])}")
    print()
    
    # Show improvement
    print("📈 Improvements:")
    print("   • Previous content: 314 sections (59.1%)")
    print(f"   • Current content: {sections_with_content} sections ({sections_with_content*100/total_sections:.1f}%)")
    print(f"   • Content improvement: +{sections_with_content - 314} sections")
    print(f"   • Previous forms: 0")
    print(f"   • Current forms: {len(bnss_data['forms'])} ✅")
    print()

if __name__ == "__main__":
    main()
