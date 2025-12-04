"""Remove all tool imports from agent files"""

import os

agent_files = [
    "agents/research_scraper_agent.py",
    "agents/patent_scraper_agent.py", 
    "agents/startup_scraper_agent.py",
    "agents/database_writer_agent.py"
]

for filepath in agent_files:
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        new_lines = []
        skip_mode = False
        
        for line in lines:
            # Skip import lines for tools
            if line.strip().startswith('from tools.') or line.strip().startswith('from crew_tools.'):
                # Comment it out instead of removing
                new_lines.append('# ' + line)
            # Handle multi-line imports
            elif 'from tools.' in line or 'from crew_tools.' in line:
                new_lines.append('# ' + line)
                if '(' in line and ')' not in line:
                    skip_mode = True
            elif skip_mode:
                new_lines.append('# ' + line)
                if ')' in line:
                    skip_mode = False
            # Change tools=[...] to tools=[]
            elif 'tools=[' in line and 'tools=[]' not in line:
                indent = len(line) - len(line.lstrip())
                new_lines.append(' ' * indent + 'tools=[],  # Empty for now\n')
            else:
                new_lines.append(line)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.writelines(new_lines)
        
        print(f"✅ Fixed {filepath}")
    else:
        print(f"❌ Not found: {filepath}")

print("\n✅ All agent files fixed!")