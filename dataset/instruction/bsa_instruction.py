import json
from pathlib import Path
from typing import Dict, List, Any


class BSAInstructionGenerator:
    """
    Generate instruction dataset from BSA.json for Small Language Model training.
    Preserves legal hierarchy: ACT → CHAPTER → SECTION → QUERY → LEGAL ANSWER
    """
    
    def __init__(self, bsa_json_path: str):
        """Initialize with path to BSA.json"""
        self.bsa_json_path = Path(bsa_json_path)
        self.bsa_data = None
        self.act_name = None
        self.short_name = None
        
    def load_bsa_data(self):
        """Load BSA.json file"""
        with open(self.bsa_json_path, 'r', encoding='utf-8') as f:
            self.bsa_data = json.load(f)
            self.act_name = self.bsa_data.get('act', 'Bharatiya Sakshya Adhiniyam, 2023')
            self.short_name = self.bsa_data.get('short_name', 'BSA')
    
    def generate_chapter_questions(self, chapter_name: str, chapter_no: int) -> List[Dict[str, str]]:
        """Generate chapter-level questions"""
        questions = []
        
        # 1. Scope question
        questions.append({
            "query": f"What is the scope of the chapter '{chapter_name}' in {self.short_name}?",
            "answer": f"Chapter {chapter_no} titled '{chapter_name}' in the {self.act_name} addresses the legal framework and evidentiary aspects related to {chapter_name.lower()} in judicial proceedings."
        })
        
        # 2. Purpose question
        questions.append({
            "query": f"What legal purpose does the chapter '{chapter_name}' serve in {self.short_name}?",
            "answer": f"The chapter '{chapter_name}' in {self.act_name} serves to establish legal guidelines and procedures for {chapter_name.lower()} matters in the law of evidence."
        })
        
        return questions
    
    def generate_section_queries(self, section: Dict, chapter_name: str, chapter_no: int) -> List[Dict[str, str]]:
        """Generate section-level queries with explanation and description"""
        section_no = section.get('section_no')
        section_name = section.get('section_name', '')
        content = section.get('content', '').strip()
        
        # Skip sections with empty content
        if not content:
            return []
        
        queries = []
        
        # Base answer template
        base_info = f"Section {section_no} of the {self.act_name} (Chapter {chapter_no}: {chapter_name})"
        
        # 1. Explanation-based query
        queries.append({
            "query": f"Explain Section {section_no} of {self.short_name}.",
            "explanation": f"{base_info} titled '{section_name}' provides legal provisions regarding {section_name.lower()}.",
            "description": content
        })
        
        # 2. Meaning-based query
        queries.append({
            "query": f"What does Section {section_no} of {self.short_name} state?",
            "explanation": f"{base_info} states the legal requirements and evidentiary provisions concerning {section_name.lower()}.",
            "description": content
        })
        
        # 3. Applicability-based query
        queries.append({
            "query": f"When does Section {section_no} of {self.short_name} apply?",
            "explanation": f"{base_info} applies in matters related to {section_name.lower()} in court proceedings.",
            "description": content
        })
        
        # 4. Application question (court proceeding specific)
        queries.append({
            "query": f"How should Section {section_no} of {self.short_name} be applied in a court proceeding?",
            "explanation": f"{base_info} should be applied by following the prescribed evidentiary procedures for {section_name.lower()}.",
            "description": content
        })
        
        # 5. Information-required question
        queries.append({
            "query": f"What information is required under Section {section_no} of {self.short_name}?",
            "explanation": f"{base_info} requires specific information and documentation as outlined in the evidentiary provisions for {section_name.lower()}.",
            "description": content
        })
        
        # 6. Authority-based question
        queries.append({
            "query": f"Which authority is responsible under Section {section_no} of {self.short_name}?",
            "explanation": f"{base_info} designates the appropriate authority responsible for {section_name.lower()} as per the evidentiary provisions.",
            "description": content
        })
        
        return queries
    
    def generate_instruction_dataset(self) -> Dict[str, Any]:
        """Generate the complete instruction dataset"""
        if not self.bsa_data:
            self.load_bsa_data()
        
        output = {
            self.short_name: {}
        }
        
        chapters = self.bsa_data.get('chapters', [])
        
        for chapter in chapters:
            chapter_no = chapter.get('chapter_no')
            chapter_name = chapter.get('chapter_name', '')
            sections = chapter.get('sections', [])
            
            chapter_key = f"chapter_{chapter_no}"
            
            # Generate chapter questions
            chapter_questions = self.generate_chapter_questions(chapter_name, chapter_no)
            
            # Initialize chapter structure
            output[self.short_name][chapter_key] = {
                "chapter_name": chapter_name,
                "chapter_questions": chapter_questions,
                "sections": {}
            }
            
            # Process each section
            for section in sections:
                section_no = section.get('section_no')
                section_name = section.get('section_name', '')
                
                # Generate section queries
                section_queries = self.generate_section_queries(section, chapter_name, chapter_no)
                
                # Only add section if it has queries (non-empty content)
                if section_queries:
                    section_key = f"section_{section_no}"
                    output[self.short_name][chapter_key]["sections"][section_key] = {
                        "section_name": section_name,
                        "qa": section_queries
                    }
        
        return output
    
    def save_instruction_dataset(self, output_path: str):
        """Generate and save the instruction dataset"""
        instruction_dataset = self.generate_instruction_dataset()
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(instruction_dataset, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Instruction dataset saved to: {output_path}")
        
        # Print statistics
        total_chapters = len(instruction_dataset[self.short_name])
        total_sections = sum(
            len(chapter['sections']) 
            for chapter in instruction_dataset[self.short_name].values()
        )
        total_chapter_questions = sum(
            len(chapter['chapter_questions']) 
            for chapter in instruction_dataset[self.short_name].values()
        )
        total_section_queries = sum(
            len(section['qa']) 
            for chapter in instruction_dataset[self.short_name].values()
            for section in chapter['sections'].values()
        )
        
        print(f"\n📊 Dataset Statistics:")
        print(f"   Total Chapters: {total_chapters}")
        print(f"   Total Sections: {total_sections}")
        print(f"   Chapter Questions: {total_chapter_questions}")
        print(f"   Section Queries: {total_section_queries}")
        print(f"   Total QA Pairs: {total_chapter_questions + total_section_queries}")


def main():
    """Main execution function"""
    # Path to BSA.json
    bsa_json_path = Path(__file__).parent.parent / "processed" / "BSA.json"
    
    # Output path
    output_path = Path(__file__).parent / "bsa_instruction_dataset.json"
    
    print(f"🔍 Reading BSA data from: {bsa_json_path}")
    
    # Create generator
    generator = BSAInstructionGenerator(bsa_json_path)
    
    # Generate and save
    generator.save_instruction_dataset(output_path)
    
    print(f"\n✨ Instruction dataset generation complete!")


if __name__ == "__main__":
    main()
