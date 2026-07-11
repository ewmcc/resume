"""
md-html.py
----------------
Converts a Markdown resume to a professionally styled, self-contained HTML page using:
  - LangChain v1 + Amazon Bedrock (Claude, Converse API) to style the Markdown into a polished resume page

Output is a single .html file with all CSS and JS inlined - no external dependencies.

Requirements:
    pip install -r requirements.txt   (langchain, langchain-aws)

AWS credentials must be configured (env vars, ~/.aws/credentials, or IAM role):
    AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_DEFAULT_REGION
"""

import re
import time
from pathlib import Path

from botocore.config import Config
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage

# -- Configuration --------------------------------------------------------------

RESUME_MD_PATH = "resume.md"
OUTPUT_HTML_PATH = "index.html"

# Theme selection: "modern" or "neobrutalism"
ACTIVE_THEME = "neobrutalism"

# Bedrock pricing (USD per million tokens) - update if rates change
INPUT_COST_PER_MTOK = 3.0
OUTPUT_COST_PER_MTOK = 15.0

# Bedrock model
MODEL_ID = (
    "arn:aws:bedrock:us-east-1:293833640144:inference-profile/global.anthropic.claude-sonnet-4-6"
)

# -- Step 1: Load Markdown and theme -----------------------------------------

resume_md = Path(RESUME_MD_PATH).read_text(encoding="utf-8")
print(f"✓ Loaded resume: {RESUME_MD_PATH} ({len(resume_md)} chars)")

theme_path = Path("themes") / f"{ACTIVE_THEME}.txt"
system_prompt = theme_path.read_text(encoding="utf-8")
print(f"✓ Loaded theme: {ACTIVE_THEME} ({len(system_prompt)} chars)")

# -- Step 2: Build the model (LangChain v1, Bedrock Converse) ---------------

model = init_chat_model(
    MODEL_ID,
    model_provider="bedrock_converse",
    provider="anthropic",  # required when model_id is a Bedrock ARN
    temperature=0.2,
    max_tokens=32000,
    config=Config(read_timeout=300, connect_timeout=30),
)

messages = [
    SystemMessage(content=system_prompt),
    HumanMessage(
        content=(
            "Here is the Markdown content of a resume. "
            "Style it into a complete, self-contained HTML document as instructed:\n\n"
            f"{resume_md}"
        )
    ),
]

# -- Step 3: Send to Claude and clean up the response ------------------------

print("✓ Sending Markdown to Claude on Bedrock for styling...")
start = time.perf_counter()
response = model.invoke(messages)
elapsed = time.perf_counter() - start

styled_html = response.text.strip()
styled_html = re.sub(r"^```(?:html)?\s*", "", styled_html)
styled_html = re.sub(r"\s*```$", "", styled_html)
print(f"✓ Received styled HTML ({len(styled_html)} chars)")

# -- Step 4: Write output ----------------------------------------------------

output_path = Path(OUTPUT_HTML_PATH)
output_path.write_text(styled_html, encoding="utf-8")
size_kb = output_path.stat().st_size / 1024
print(f"✓ Styled HTML saved: {OUTPUT_HTML_PATH} ({size_kb:.1f} KB)")

# -- Step 5: Run summary (tokens & cost) -------------------------------------

usage = response.usage_metadata

print()
print("-- Run Summary " + "-" * 45)
print(f"  Runtime  :  {elapsed:.1f} s")
if usage:
    in_tok = usage["input_tokens"]
    out_tok = usage["output_tokens"]
    total_tok = usage.get("total_tokens", in_tok + out_tok)
    in_cost = (in_tok / 1_000_000) * INPUT_COST_PER_MTOK
    out_cost = (out_tok / 1_000_000) * OUTPUT_COST_PER_MTOK
    print(f"  Tokens   :  {in_tok:,} in  /  {out_tok:,} out  /  {total_tok:,} total")
    print(
        f"  Cost     :  ${in_cost:.4f} in  +  ${out_cost:.4f} out  =  "
        f"${in_cost + out_cost:.4f} total"
    )
else:
    print("  Tokens   :  N/A (usage_metadata unavailable)")
print(f"  Output   :  {OUTPUT_HTML_PATH} ({size_kb:.1f} KB)")
print("-" * 60)
print()
print("🎉 Done! Open index.html in a browser to preview.")
