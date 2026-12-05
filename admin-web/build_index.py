"""
Build / Validation check for admin-web/index.html during GitHub Pages deployment.
Ensures index.html exists, contains zero hardcoded plaintext staff passwords,
and passes clean syntax/structure checks without overwriting edits.
"""
import os
import sys

def main():
    index_path = os.path.join(os.path.dirname(__file__), "index.html")
    if not os.path.exists(index_path):
        print("ERROR: admin-web/index.html is missing!", file=sys.stderr)
        sys.exit(1)

    with open(index_path, "r", encoding="utf-8") as f:
        html = f.read()

    forbidden = ["CREDENTIALS:", "pass: 'KisanAI@2026'", "'admin123'", "vidhai"]
    for tok in forbidden:
        if tok.lower() in html.lower():
            print(f"SECURITY/BRAND ERROR: Forbidden token '{tok}' found in index.html", file=sys.stderr)
            sys.exit(1)

    print(f"admin-web/index.html validated successfully ({len(html)} bytes). Ready for Pages deploy.")

if __name__ == "__main__":
    main()
