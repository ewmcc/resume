# resume

A Python script that converts a Markdown resume into a self-contained HTML portfolio page using Claude on AWS Bedrock, via LangChain, in a single API call.

---

## Overview

`md-html.py` reads `resume.md` and sends it to Claude via LangChain (`init_chat_model`) using the Bedrock Converse API. The model handles only visual presentation - all text, links, and data are preserved verbatim from the source. The output is written to `index.html`: a single file with all CSS and JavaScript inlined, no external dependencies.

---

## Themes

Two design themes are included in the `themes/` folder. Set the active theme by changing `ACTIVE_THEME` in `md-html.py`:

### Available Themes

- **`modern`** - Contemporary design with gradient accents, soft shadows, rounded cards, smooth transitions, and a glassmorphic nav bar. Emphasis on visual hierarchy and subtle animation.

- **`neobrutalism`** - Bold, structured design built on thick borders and hard offset drop-shadows instead of soft shadows or gradients. Uses a muted, multi-color block palette (off-white paper, slate ink, plus sage, terracotta, ochre, and slate-blue accents assigned to different sections) rather than the loud neon typically associated with neobrutalism.

Each theme includes its own design system (colors, typography, spacing), component styling (buttons, cards, timeline, tabs), and JavaScript behaviors (dark mode, scroll-spy, accordions), specified in the theme's system prompt.

---

## How It Works

1. **Load** - reads `resume.md` and the selected theme's system prompt as plain text
2. **Prompt** - sends a two-part message to Claude:
   - A **system prompt** specifying the design system (CSS custom properties, light/dark mode, print stylesheet), page regions (nav, hero, skills, experience timeline, education, presentations, publications, etc.), required JS behaviors, and an instruction to preserve every word and link unchanged
   - A **human message** delivering the raw Markdown content
3. **Write** - strips any accidental code fences from the response and saves the result to `index.html`

### Why the system prompt is designed this way

Front-loading the architectural constraints - section IDs, ARIA roles, responsive breakpoints, print media rules, JS interaction patterns - into the system message lets Claude produce a fully integrated page in a single pass with no follow-up iteration. Separating system (structure/design) from human (content) messages also reinforces the content-preservation constraint at the model level.

---

## Output

A self-contained `index.html` including:
- CSS design system with light and dark mode (CSS custom properties, no frameworks)
- Sticky nav with scroll-spy and mobile hamburger menu
- Hero header, skills section, vertical experience timeline with accordions
- Tabbed presentations section and filterable publications list
- Print stylesheet that expands all accordions, removes UI chrome, and reformats to single column

---

## Cost Estimate

Approximate cost using Claude on AWS Bedrock (pay-per-token pricing). Actual token counts vary with resume length and theme prompt size, and rates may change over time - check current Bedrock pricing before relying on these numbers.

| | Tokens (approx.) | Rate | Cost (approx.) |
|---|---|---|---|
| Input (system prompt + resume) | ~5,000 | $3 / MTok | ~$0.02 |
| Output (full HTML page) | ~20,000-25,000 | $15 / MTok | ~$0.30-0.40 |
| **Total** | | | **~$0.30-0.40 per run** |

---

## Setup

### 1. Create and Activate Virtual Environment

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure AWS Credentials

```bash
$env:AWS_ACCESS_KEY_ID = "your-access-key"
$env:AWS_SECRET_ACCESS_KEY = "your-secret-key"
$env:AWS_DEFAULT_REGION = "us-east-1"
```

## Usage

**Ensure the virtual environment is activated:**
```bash
.venv\Scripts\activate
```

**Then run the script:**
```bash
python md-html.py
```

Reads `resume.md` → writes `index.html`.

### Selecting a Theme

Open `md-html.py` and change the `ACTIVE_THEME` variable:

```python
# Theme selection: "modern" or "neobrutalism"
ACTIVE_THEME = "neobrutalism"
```

Then run the script. The chosen theme's system prompt will style the HTML according to its design system.
