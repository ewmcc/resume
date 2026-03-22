"""
md-html.py
----------------
Converts a Markdown resume to a professionally styled, self-contained HTML page using:
  - LangChain + Amazon Bedrock (Claude) to style the Markdown into a polished resume page

Output is a single .html file with all CSS inlined — no external dependencies.

Requirements:
    pip install langchain-aws langchain-core

AWS credentials must be configured (env vars, ~/.aws/credentials, or IAM role):
    AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_DEFAULT_REGION
"""

import re
import time
from pathlib import Path

from botocore.config import Config
from langchain_aws import ChatBedrock
from langchain_core.messages import HumanMessage, SystemMessage

# ── Configuration ──────────────────────────────────────────────────────────────

RESUME_MD_PATH = "resume.md"
OUTPUT_HTML_PATH = "index.html"

# Bedrock pricing (USD per million tokens) — update if rates change
INPUT_COST_PER_MTOK = 3.0
OUTPUT_COST_PER_MTOK = 15.0

# Bedrock model
MODEL_ID = (
    "arn:aws:bedrock:us-east-1:293833640144:"
    "inference-profile/global.anthropic.claude-sonnet-4-6"
)

# ── Step 1: Load Markdown ────────────────────────────────────────────────────

def load_markdown(path: str) -> str:
    """Read a Markdown file from disk and return its contents as a string."""
    content = Path(path).read_text(encoding="utf-8")
    print(f"✓ Loaded resume: {path} ({len(content)} chars)")
    return content


# ── Step 2: Style via Claude on Bedrock ───────────────────────────────────────

# Instructs Claude to act as a front-end developer/creative director.
# Front-loads all layout, design-system, JS, and content-preservation constraints
# so the model can produce a complete, production-quality page in a single pass.
STYLE_SYSTEM_PROMPT = """You are a world-class front-end developer and creative director. \
Your task: take the semantic HTML content of a resume and return a stunning, \
fully interactive, self-contained HTML portfolio page that showcases the power of AI-driven design.

━━━ VISUAL DESIGN ━━━
- Choose a bold, cohesive two-tone color palette of your own design — make it impressive and memorable
  (e.g. deep navy + electric teal, charcoal + amber gold, or another striking pairing — your call)
- Use CSS custom properties (--color-*, --font-*, --space-*) for the entire design system
- Dark mode and light mode: implement BOTH using CSS custom properties on :root and :root.dark
- System font stack only (no Google Fonts, no CDN links whatsoever)
- Generous micro-typography: letter-spacing on headings, relaxed line-height on body, optical sizing
- Smooth CSS transitions (200–400ms ease) on ALL interactive elements
- Card hover effects: translateY(-4px) + elevated box-shadow on hover/focus
- Subtle fade-in-up animation for section cards as they enter the viewport (IntersectionObserver)
- Glassmorphism or frosted-glass effect on the nav bar (backdrop-filter: blur)
- All CSS in a single <style> block — no external stylesheets

━━━ PAGE ARCHITECTURE ━━━
Build the page with the following distinct regions:

1. STICKY TOP NAV BAR
   - Frosted-glass background, full bleed, z-index above all content
   - Left: the person's name as a small wordmark that smooth-scrolls to #hero on click
   - Center: anchor links to every section (Summary, Skills, Experience, Education, Research, Awards, Presentations, Publications)
   - Right: Dark/Light mode toggle button (moon/sun icon, vanilla JS toggles class `dark` on <html>)
   - Active section highlight: use IntersectionObserver to add class `active` to the matching nav link as the user scrolls
   - On mobile (<768px): collapse section links into a hamburger menu (JS toggle)

2. HERO HEADER CARD
   - Full-width card with gradient background using the chosen palette
   - Large name (3rem+), credential suffix styled as a separate badge pill
   - Animated accent underline (CSS @keyframes width 0→100%)
   - Contact info as inline chip components (icon + text, pill shape)
   - Social/profile links as icon-style buttons

3. PROFESSIONAL SUMMARY
   - Wide card, pull-quote styling with a large decorative opening quotation mark
   - Subtle left border accent

4. TECHNICAL SKILLS
   - Render each skill category as a labeled group
   - Each individual skill is a pill/badge (rounded, colored background, hover lift)
   - Group pills by category with a small category label above each row

5. WORK EXPERIENCE — VERTICAL TIMELINE
   - Vertical timeline spine (CSS border-left on a container)
   - Each role is a card positioned to the right of the spine with a circle node on the spine
   - Card contains: company name, role title, date-range badge (pill), location
   - Bullet points are inside a <details><summary> accordion: summary says "Show responsibilities ▾" / "Hide ▴" — toggle with CSS + minimal JS for the arrow animation
   - If a person has multiple roles at the same company, group them under a company header with nested role cards

6. EDUCATION
   - Two-column card grid (degree card: institution, degree, date, location)
   - Graduation cap emoji or SVG icon accent

7. RESEARCH EXPERIENCE
   - Compact card list with role, institution, dates as badges

8. AWARDS & FELLOWSHIPS
   - Icon-card grid (2 or 3 columns): each award gets a trophy/star icon, award name, year, org
   - Subtle shimmer/shine animation on hover (CSS @keyframes)

9. PRESENTATIONS
   - Tabbed interface (Short Courses / Oral / Poster) — tabs switch visible content via JS + aria-selected
   - Each presentation is a compact card row

10. PUBLICATIONS
    - Filter toggle bar: buttons for "All", "First Author", "Middle Author"
    - JS adds/removes class `hidden` (display:none) on cards based on data attribute `data-type`
    - Each publication is a card: authors, year, title, journal as styled metadata
    - First-author cards get a distinct accent badge "First Author"

━━━ JAVASCRIPT (vanilla only, no frameworks, no CDN) ━━━
- Dark/light toggle: toggles class `dark` on document.documentElement; persists to localStorage
- Nav scroll-spy: IntersectionObserver watches section elements, updates .active class on nav anchors
- Hamburger menu: toggles .open on the mobile nav
- Scroll fade-in: IntersectionObserver adds .visible class to .fade-card elements on entry
- Accordion details: native <details>/<summary> for experience bullets (no extra JS needed)
- Publication filter: click handlers on filter buttons, toggle `hidden` class on publication cards
- Tab interface for presentations: click handlers set aria-selected and toggle .active-tab
- All JS in a single <script> block at end of <body> — no external scripts

━━━ PRINT STYLESHEET ━━━
@media print:
- Hide: nav bar, dark/light toggle, hamburger, filter buttons, tab buttons, expand/collapse controls
- Remove all animations and transitions
- Expand ALL accordion details (details[open] via print JS or CSS content-visibility)
- Show ALL publication cards regardless of filter state
- Collapse to single-column, clean typography, no shadows or box-shadows
- Page-break-inside: avoid on cards; page-break-before: always on major sections if needed
- Max-width: 100%; margins: 0.5in

━━━ STRUCTURE REQUIREMENTS ━━━
- Return ONLY the complete HTML document — starting with <!DOCTYPE html> and ending with </html>
- Do NOT wrap the output in markdown code fences (no ```html or ```)
- Do NOT include any explanation, preamble, or text outside the HTML
- Preserve ALL text content from the input exactly — do not paraphrase, summarize, or omit anything
- Keep all hyperlinks (<a> tags) intact as they appear in the source
- The input HTML may include emoji characters — keep them as-is
- Use semantic HTML5 elements: <nav>, <header>, <main>, <section>, <article>, <footer>
- All sections must have id attributes matching the nav anchor hrefs
- ARIA roles and aria-label attributes on interactive controls for accessibility
"""


def style_html(markdown_text: str) -> str:
    """
    Send a Markdown resume to Claude on Bedrock and return a styled HTML page.

    Constructs a two-part prompt: a system message specifying the full design system,
    page architecture, and JS behaviors, and a human message delivering the Markdown.
    All source content is preserved verbatim — only visual presentation is generated.

    Args:
        markdown_text: Raw Markdown content of the resume.

    Returns:
        A complete, self-contained HTML document as a string.
    """
    llm = ChatBedrock(
        model_id=MODEL_ID,
        provider="anthropic",
        model_kwargs={"max_tokens": 32000, "temperature": 0.2},
        config=Config(read_timeout=300, connect_timeout=30),
    )

    messages = [
        SystemMessage(content=STYLE_SYSTEM_PROMPT),
        HumanMessage(
            content=(
                "Here is the Markdown content of a resume. "
                "Style it into a complete, self-contained HTML document as instructed:\n\n"
                f"{markdown_text}"
            )
        ),
    ]

    print("✓ Sending Markdown to Claude on Bedrock for styling...")
    response = llm.invoke(messages)
    styled = response.content.strip()

    # Strip accidental markdown fences if Claude wraps the output
    styled = re.sub(r"^```(?:html)?\s*", "", styled)
    styled = re.sub(r"\s*```$", "", styled)

    print(f"✓ Received styled HTML ({len(styled)} chars)")

    # Token usage & cost
    usage = getattr(response, "usage_metadata", None)
    if usage:
        in_tok = usage.get("input_tokens", 0)
        out_tok = usage.get("output_tokens", 0)
        total_tok = usage.get("total_tokens", in_tok + out_tok)
        in_cost = (in_tok / 1_000_000) * INPUT_COST_PER_MTOK
        out_cost = (out_tok / 1_000_000) * OUTPUT_COST_PER_MTOK
        response._logging = dict(
            in_tok=in_tok, out_tok=out_tok, total_tok=total_tok,
            in_cost=in_cost, out_cost=out_cost
        )
    else:
        response._logging = None

    return styled, response._logging


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    """Orchestrate the Markdown → styled HTML pipeline: load, prompt, and write."""
    start = time.perf_counter()

    # 1. Load Markdown source
    markdown_text = load_markdown(RESUME_MD_PATH)

    # 2. Ask Claude to style the Markdown into a polished resume page
    styled_html, token_log = style_html(markdown_text)

    # 3. Write output
    output_path = Path(OUTPUT_HTML_PATH)
    output_path.write_text(styled_html, encoding="utf-8")
    size_kb = output_path.stat().st_size / 1024
    print(f"✓ Styled HTML saved: {OUTPUT_HTML_PATH} ({size_kb:.1f} KB)")

    elapsed = time.perf_counter() - start

    # ── Run summary ────────────────────────────────────────────────────────
    print()
    print("── Run Summary " + "─" * 45)
    print(f"  Runtime  :  {elapsed:.1f} s")
    if token_log:
        print(
            f"  Tokens   :  {token_log['in_tok']:,} in  /  "
            f"{token_log['out_tok']:,} out  /  "
            f"{token_log['total_tok']:,} total"
        )
        print(
            f"  Cost     :  "
            f"${token_log['in_cost']:.4f} in  +  "
            f"${token_log['out_cost']:.4f} out  =  "
            f"${token_log['in_cost'] + token_log['out_cost']:.4f} total"
        )
    else:
        print("  Tokens   :  N/A (usage_metadata unavailable)")
    print(f"  Output   :  {OUTPUT_HTML_PATH} ({size_kb:.1f} KB)")
    print("─" * 60)
    print()
    print("🎉 Done! Open index.html in a browser to preview.")


if __name__ == "__main__":
    main()