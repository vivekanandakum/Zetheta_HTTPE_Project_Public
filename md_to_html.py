import markdown
import codecs

with open("HTTPE_VivekanandaKumbhar_MainReport_V3.md", "r", encoding="utf-8") as f:
    text = f.read()

# Convert to HTML with tables and code blocks support
html = markdown.markdown(text, extensions=['fenced_code', 'tables'])

# Add some nice CSS so it looks like a professional PDF when printed
css = """
<style>
body { font-family: 'Segoe UI', Arial, sans-serif; line-height: 1.6; margin: 40px; color: #333; }
pre { background: #f8f9fa; padding: 15px; border-radius: 5px; overflow-x: auto; border: 1px solid #e9ecef; }
code { font-family: Consolas, monospace; font-size: 0.9em; }
table { border-collapse: collapse; width: 100%; margin-bottom: 20px; }
th, td { border: 1px solid #ddd; padding: 10px; text-align: left; }
th { background-color: #f2f2f2; }
h1 { color: #2c3e50; border-bottom: 2px solid #eee; padding-bottom: 10px; margin-top: 40px;}
h2 { color: #34495e; margin-top: 30px;}
h3 { color: #7f8c8d; }
a { color: #3498db; text-decoration: none; }
</style>
"""

final_html = f"<!DOCTYPE html><html><head><meta charset='utf-8'>{css}</head><body>{html}</body></html>"

with codecs.open("HTTPE_VivekanandaKumbhar_MainReport_V3.html", "w", encoding="utf-8") as f:
    f.write(final_html)

print("HTML generated successfully!")
