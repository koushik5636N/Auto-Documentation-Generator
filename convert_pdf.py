import markdown
import asyncio
from playwright.async_api import async_playwright
import os

def convert():
    print("Reading markdown file...")
    with open("Project_Report.md", "r", encoding="utf-8") as f:
        text = f.read()

    print("Converting markdown to HTML...")
    # Add extensions to ensure tables and code snippets are parsed
    html = markdown.markdown(text, extensions=['tables', 'fenced_code'])

    # Standard styling and mermaid script inclusion
    full_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {{ font-family: 'Helvetica Neue', Arial, sans-serif; line-height: 1.6; margin: 40px; color: #333; }}
  h1, h2, h3 {{ color: #222; }}
  table {{ border-collapse: collapse; width: 100%; margin-bottom: 20px; }}
  th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
  th {{ background-color: #f2f2f2; }}
  pre {{ background: #f4f4f4; padding: 15px; overflow-x: auto; border-radius: 5px; }}
  code {{ font-family: monospace; background: #eee; padding: 2px 4px; border-radius: 3px; }}
  .mermaid {{ text-align: center; margin: 20px 0; }}
</style>
<!-- Load Mermaid to render the graphs in our markdown -->
<script type="module">
  import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs';
  mermaid.initialize({{ startOnLoad: true }});
</script>
</head>
<body>
{html}
</body>
</html>
"""

    html_path = "temp_report.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(full_html)

async def generate_pdf():
    print("Launching headless Chromium browser to render document to PDF... (This may take a minute due to the massive size)")
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        
        filepath = os.path.abspath("temp_report.html")
        
        # We must load using file protocol URL
        # Increase timeout drastically since the HTML is very large (~1.6 million chars)
        await page.goto(f"file:///{filepath}", wait_until="networkidle", timeout=120000)
        
        # Wait a few seconds specifically to let Mermaid.js initialize and render diagrams
        await page.wait_for_timeout(5000)
        
        print("Rendering and saving PDF blob...")
        await page.pdf(path="Project_Report.pdf", format="A4", print_background=True, margin={"top": "1cm", "bottom": "1cm"})
        
        await browser.close()
    
    print("Project_Report.pdf generated successfully!")

if __name__ == "__main__":
    convert()
    asyncio.run(generate_pdf())
