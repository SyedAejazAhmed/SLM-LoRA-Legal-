import json
import os
from pathlib import Path
from typing import Union, List, Dict, Tuple

# Try to import tiktoken for accurate token counting
try:
    import tiktoken
    TIKTOKEN_AVAILABLE = True
except ImportError:
    TIKTOKEN_AVAILABLE = False


def count_tokens(text: str, encoding_name: str = "cl100k_base") -> int:
    """
    Count tokens in text using tiktoken if available, otherwise word-based approximation.
    """
    if TIKTOKEN_AVAILABLE:
        try:
            encoding = tiktoken.get_encoding(encoding_name)
            return len(encoding.encode(text))
        except:
            pass
    
    # Fallback: word-based approximation (roughly 1.3 tokens per word)
    words = len(text.split())
    return int(words * 1.3)


def extract_text_from_json(data) -> str:
    """
    Recursively extract all text content from JSON data.
    """
    if isinstance(data, str):
        return data
    elif isinstance(data, dict):
        return ' '.join(extract_text_from_json(v) for v in data.values())
    elif isinstance(data, list):
        return ' '.join(extract_text_from_json(item) for item in data)
    elif data is None:
        return ''
    else:
        return str(data)


def count_contexts_in_json(file_path: str) -> int:
    """
    Count contexts in a JSON file.
    Handles various JSON structures:
    - List of items (returns length)
    - Dict with 'context' key (returns length if it's a list)
    - Dict with 'contexts' key (returns length if it's a list)
    - List of dicts where each has a 'context' field (returns count of items)
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # If data is a list, return its length
        if isinstance(data, list):
            return len(data)
        
        # If data is a dict, check for common context keys
        if isinstance(data, dict):
            if 'context' in data:
                if isinstance(data['context'], list):
                    return len(data['context'])
                return 1
            elif 'contexts' in data:
                if isinstance(data['contexts'], list):
                    return len(data['contexts'])
                return 1
            # If dict has other keys, count top-level keys
            return len(data)
        
        return 0
    
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON in {file_path}: {e}")
        return 0
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return 0


def count_tokens_in_json(file_path: str) -> int:
    """
    Count total tokens in a JSON file.
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Extract all text from JSON
        text = extract_text_from_json(data)
        
        # Count tokens
        return count_tokens(text)
    
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON in {file_path}: {e}")
        return 0
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return 0


def analyze_json_files(directory: Union[str, Path] = None, file_paths: List[str] = None) -> Dict[str, Tuple[int, int]]:
    """
    Analyze multiple JSON files and return context counts and token counts.
    
    Args:
        directory: Directory path to scan for JSON files
        file_paths: List of specific JSON file paths to analyze
    
    Returns:
        Dictionary with filename as key and (context_count, token_count) tuple as value
    """
    results = {}
    
    if directory:
        directory = Path(directory)
        json_files = list(directory.rglob('*.json'))
        
        for json_file in json_files:
            context_count = count_contexts_in_json(str(json_file))
            token_count = count_tokens_in_json(str(json_file))
            results[str(json_file.relative_to(directory))] = (context_count, token_count)
    
    elif file_paths:
        for file_path in file_paths:
            context_count = count_contexts_in_json(file_path)
            token_count = count_tokens_in_json(file_path)
            results[os.path.basename(file_path)] = (context_count, token_count)
    
    return results


def print_results(results: Dict[str, Tuple[int, int]]):
    """Print results in a formatted table."""
    if not results:
        print("No JSON files found or analyzed.")
        return
    
    if not TIKTOKEN_AVAILABLE:
        print("\n⚠️  Note: tiktoken not installed. Using word-based token approximation.")
        print("   Install with: pip install tiktoken\n")
    
    print("\n" + "="*80)
    print(f"{'File Name':<40} {'Contexts':>12} {'Tokens':>15}")
    print("="*80)
    
    total_contexts = 0
    total_tokens = 0
    for filename, (context_count, token_count) in sorted(results.items()):
        print(f"{filename:<40} {context_count:>12,} {token_count:>15,}")
        total_contexts += context_count
        total_tokens += token_count
    
    print("="*80)
    print(f"{'TOTAL':<40} {total_contexts:>12,} {total_tokens:>15,}")
    print("="*80 + "\n")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Count contexts in JSON files')
    parser.add_argument('-d', '--directory', type=str, help='Directory to scan for JSON files')
    parser.add_argument('-f', '--files', nargs='+', help='Specific JSON files to analyze')
    
    args = parser.parse_args()
    
    if args.directory:
        results = analyze_json_files(directory=args.directory)
    elif args.files:
        results = analyze_json_files(file_paths=args.files)
    else:
        # Default: scan current directory and subdirectories
        current_dir = Path(__file__).parent
        print(f"Scanning directory: {current_dir}")
        results = analyze_json_files(directory=current_dir)
    
    print_results(results)
