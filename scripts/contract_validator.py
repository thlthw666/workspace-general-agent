#!/usr/bin/env python3
import json
import sys
import argparse

def validate_contract(data):
    required_fields = ["status", "result", "evidence"]
    allowed_statuses = ["success", "failed", "blocked"]
    
    missing = [f for f in required_fields if f not in data]
    if missing:
        return False, f"Missing required fields: {', '.join(missing)}"
    
    status = data.get("status", "").lower()
    if status not in allowed_statuses:
        return False, f"Invalid status: '{status}'. Must be one of {allowed_statuses}"
    
    evidence = str(data.get("evidence", "")).strip()
    if not evidence or len(evidence) < 5:
        return False, "Evidence is too short or empty. Provide a link, file path, or verification output."
    
    return True, "Valid Contract"

def main():
    parser = argparse.ArgumentParser(description="Validate Sub-agent Deliverable Contract")
    parser.add_argument("json_file", nargs='?', help="Path to JSON file to validate")
    parser.add_argument("--json", help="Direct JSON string to validate")
    args = parser.parse_args()

    try:
        if args.json:
            data = json.loads(args.json)
        elif args.json_file:
            with open(args.json_file, 'r') as f:
                data = json.load(f)
        else:
            # Try reading from stdin
            data = json.load(sys.stdin)
    except Exception as e:
        print(f"FAILED: Invalid JSON format. {e}")
        sys.exit(1)

    # Normalize keys to lowercase for robustness
    data = {k.lower(): v for k, v in data.items()}
    
    is_valid, msg = validate_contract(data)
    if is_valid:
        print(f"PASS: {msg}")
        sys.exit(0)
    else:
        print(f"DENY: {msg}")
        sys.exit(1)

if __name__ == "__main__":
    main()
