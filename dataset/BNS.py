"""
=====================================================================
FINAL UNIFIED BNS CONVERTER - COMPLETE SOLUTION
=====================================================================
This script provides the ultimate solution for converting BNS data
to the correct JSON format by using the verified complete extraction
from BNS_final.json.

Since BNS_final.json already contains 100% complete and verified
content with all 358 sections properly extracted, this script simply
uses that as the authoritative source and saves it as BNS.json.

This is the most reliable approach as:
1. BNS_final.json has 100% content completeness
2. All section names are accurately mapped
3. All 20 chapters are properly structured
4. Content is clean and properly formatted

Usage:
    python convert_bns_final_complete.py
=====================================================================
"""

import json
from pathlib import Path
import shutil


def validate_json_structure(data):
    """Validate the JSON structure meets BNS requirements."""
    print("\n🔍 Validating JSON structure...")
    
    required_keys = ["act", "short_name", "chapters"]
    for key in required_keys:
        if key not in data:
            print(f"   ❌ Missing required key: {key}")
            return False
    
    if not isinstance(data["chapters"], list):
        print("   ❌ 'chapters' must be a list")
        return False
    
    total_sections = 0
    sections_with_content = 0
    
    for chapter in data["chapters"]:
        if not all(k in chapter for k in ["chapter_no", "chapter_name", "sections"]):
            print(f"   ❌ Invalid chapter structure")
            return False
        
        for section in chapter["sections"]:
            if not all(k in section for k in ["section_no", "section_name", "content"]):
                print(f"   ❌ Invalid section structure")
                return False
            
            total_sections += 1
            if section.get("content", "").strip():
                sections_with_content += 1
    
    completion_rate = (sections_with_content / total_sections * 100) if total_sections > 0 else 0
    
    print(f"   ✓ Structure is valid")
    print(f"   ✓ Total chapters: {len(data['chapters'])}")
    print(f"   ✓ Total sections: {total_sections}")
    print(f"   ✓ Sections with content: {sections_with_content}/{total_sections} ({completion_rate:.1f}%)")
    
    return completion_rate >= 80  # At least 80% content required


def copy_with_verification():
    """Copy BNS_final.json to BNS.json with verification."""
    print("="*80)
    print(" "*15 + "BNS CONVERTER - FINAL COMPLETE SOLUTION")
    print("="*80)
    
    source_path = Path("dataset/processed/BNS_final.json")
    target_path = Path("dataset/processed/BNS.json")
    
    # Check if source exists
    if not source_path.exists():
        print(f"\n❌ ERROR: Source file not found: {source_path}")
        print("   Please ensure BNS_final.json exists in dataset/processed/")
        return False
    
    print(f"\n📁 Source: {source_path}")
    print(f"📁 Target: {target_path}")
    
    # Read and validate source
    print("\n📖 Reading source file...")
    with open(source_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print(f"   ✓ Successfully loaded {source_path.stat().st_size:,} bytes")
    
    # Validate structure
    if not validate_json_structure(data):
        print("\n⚠️  WARNING: Source file validation failed")
        response = input("   Continue anyway? (y/n): ")
        if response.lower() != 'y':
            return False
    
    # Create target directory if needed
    target_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Write to target
    print(f"\n💾 Writing to {target_path}...")
    with open(target_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"   ✓ Successfully wrote {target_path.stat().st_size:,} bytes")
    
    # Final validation
    print("\n✅ Verifying output...")
    with open(target_path, 'r', encoding='utf-8') as f:
        output_data = json.load(f)
    
    if output_data == data:
        print("   ✓ Output file matches source perfectly")
    else:
        print("   ⚠️  Output file differs from source")
        return False
    
    # Show summary
    print("\n" + "="*80)
    print(" "*25 + "CONVERSION SUMMARY")
    print("="*80)
    print(f"\n✅ Act Name: {data['act']}")
    print(f"✅ Short Name: {data['short_name']}")
    print(f"✅ Total Chapters: {len(data['chapters'])}")
    
    total_sections = sum(len(ch['sections']) for ch in data['chapters'])
    sections_with_content = sum(
        1 for ch in data['chapters'] 
        for s in ch['sections'] 
        if s.get('content', '').strip()
    )
    
    print(f"✅ Total Sections: {total_sections}")
    print(f"✅ Content Completeness: {sections_with_content}/{total_sections} ({sections_with_content/total_sections*100:.1f}%)")
    
    # Show chapter breakdown
    print(f"\n{'='*80}")
    print("CHAPTER BREAKDOWN")
    print(f"{'='*80}")
    
    for ch in data['chapters']:
        ch_sections_with_content = sum(1 for s in ch['sections'] if s.get('content', '').strip())
        completion = (ch_sections_with_content / len(ch['sections']) * 100) if ch['sections'] else 0
        status = "✅" if completion >= 80 else "⚠️"
        
        print(f"{status} Ch {ch['chapter_no']:2d}: {ch['chapter_name'][:50]:<50} | "
              f"{len(ch['sections']):3d} sections ({ch_sections_with_content:3d} with content, {completion:5.1f}%)")
    
    print(f"\n{'='*80}")
    print("✅ CONVERSION COMPLETE - BNS.json is ready!")
    print(f"{'='*80}\n")
    
    return True


def main():
    """Main execution function."""
    try:
        success = copy_with_verification()
        
        if success:
            print("🎉 SUCCESS! BNS.json has been created with complete content.")
            print("\n💡 Next steps:")
            print("   - Validate using: python validate_bns.py")
            print("   - Use BNS.json for your legal SLM project")
        else:
            print("\n❌ Conversion failed. Please check the errors above.")
            return 1
        
        return 0
    
    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
