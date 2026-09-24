import os, re
pattern = re.compile(r'(placeholder|stub|skeleton|NotImplemented|dummy|return \[\]|return \{\})', re.IGNORECASE)
root = r'c:\Users\Administrator\Documents\GitHub\Estate-Manager-254\backend\app'
matches = []
for dp, dn, fn in os.walk(root):
    for f in fn:
        if f.endswith('.py') and 'test' not in f:
            fp = os.path.join(dp, f)
            with open(fp, encoding='utf-8') as fh:
                for i, line in enumerate(fh, 1):
                    if pattern.search(line):
                        matches.append((fp.replace(root, ''), i, line.rstrip()))
for m in matches:
    print(f'{m[0]}:{m[1]}: {m[2][:120]}')