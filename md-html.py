"""
md-html.py
----------------
Converts a Markdown resume to a professionally styled, self-contained HTML page using:
  - LangChain + Amazon Bedrock (Claude) to style the Markdown into a polished resume page

Output is a single .html file with all CSS inlined - no external dependencies.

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

# Theme selection: "retro", "modern", or "minimal"
ACTIVE_THEME = "minimal"

# Bedrock pricing (USD per million tokens) - update if rates change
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


def load_theme(theme_name: str) -> str:
    """
    Load a theme system prompt from the themes/ directory.

    Args:
        theme_name: Name of the theme (e.g., 'retro', 'modern', 'minimal')

    Returns:
        The complete system prompt for the specified theme.

    Raises:
        FileNotFoundError: If the theme file does not exist.
    """
    theme_path = Path("themes") / f"{theme_name}.txt"
    if not theme_path.exists():
        raise FileNotFoundError(
            f"Theme file not found: {theme_path}\n"
            f"Available themes should be in: themes/retro.txt, themes/modern.txt, themes/minimal.txt"
        )
    content = theme_path.read_text(encoding="utf-8")
    print(f"✓ Loaded theme: {theme_name} ({len(content)} chars)")
    return content


# ── Step 2: Style via Claude on Bedrock ───────────────────────────────────────


def style_html(markdown_text: str) -> str:
    """
    Send a Markdown resume to Claude on Bedrock and return a styled HTML page.

    Constructs a two-part prompt: a system message specifying the full design system,
    page architecture, and JS behaviors, and a human message delivering the Markdown.
    All source content is preserved verbatim - only visual presentation is generated.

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

    system_prompt = load_theme(ACTIVE_THEME)

    messages = [
        SystemMessage(content=system_prompt),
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