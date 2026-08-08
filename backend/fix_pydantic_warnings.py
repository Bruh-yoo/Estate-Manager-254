#!/usr/bin/env python3
"""
Fix Pydantic deprecation warnings by converting class-based Config to model_config.
"""

import re
import os

files = [
    'app/schemas/governance.py',
    'app/schemas/finance.py',
    'app/schemas/security.py',
    'app/schemas/maintenance.py',
    'app/schemas/ai.py',
    'app/schemas/combined_modules.py',
    'app/schemas/property.py',
    'app/core/ai_config.py',
]

for filepath in files:
    if not os.path.exists(filepath):
        print(f"Skipping {filepath} - not found")
        continue
    
    with open(filepath, 'r') as f:
        content = f.read()
    
    original = content
    
    # Add ConfigDict import if needed
    if 'from pydantic import' in content and 'ConfigDict' not in content:
        content = content.replace('from pydantic import BaseModel', 'from pydantic import BaseModel, ConfigDict')
    
    # Replace class Config: blocks with model_config = ConfigDict(...)
    # Pattern 1: with docstring
    pattern1 = r'class Config:\s*\n\s*""".*?"""\s*\n\s*from_attributes = True'
    replacement1 = 'model_config = ConfigDict(from_attributes=True)'
    content = re.sub(pattern1, replacement1, content, flags=re.DOTALL)
    
    # Pattern 2: without docstring
    pattern2 = r'class Config:\s*\n\s*from_attributes = True'
    content = re.sub(pattern2, replacement1, content)
    
    if content != original:
        with open(filepath, 'w') as f:
            f.write(content)
        print(f"Fixed {filepath}")
    else:
        print(f"No changes needed for {filepath}")

print("Done!")