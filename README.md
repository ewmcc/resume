# resume

A Python script that converts a Markdown resume into a fully interactive, self-contained HTML portfolio page using Claude Sonnet 4.6 on AWS Bedrock - in a single API call, in about 4 minutes.

---

## Overview

`md-html.py` reads `resume.md`, constructs a structured prompt, and sends it to Claude via LangChain + Amazon Bedrock. The model handles only visual presentation - all text, links, and data are preserved verbatim from the source. The output is written directly to `index.html`: a single file with all CSS and JavaScript inlined, no external dependencies.

---

## Themes

Three design themes are included in the `themes/` folder. Set the active theme by modifying `ACTIVE_THEME` in `md-html.py`:

### Available Themes

- **`minimal`** - Clean, grayscale aesthetic with maximum whitespace. No animations, no colors (except optional single accent). Typography-driven, performance-first design. Ideal for traditional/formal resumes.

- **`modern`** - Contemporary design with gradient accents, smooth transitions, and glassmorphic UI elements. Emphasis on visual hierarchy and subtle animations. Best for creative/tech industries.

- **`retro`** - Authentic 1990s Windows 95/98-inspired UI with bright yellow (#FFFF00), black borders, and beveled 3D buttons. Hard drop shadows, monospace typography, and classic system UI patterns. Perfect for showcasing personality and standing out.

Each theme includes its own design system (colors, typography, spacing), component styling (buttons, cards, timeline, tabs), and JavaScript behaviors (dark mode, scroll-spy, accordions), all specified in the theme's system prompt.

---

## How It Works

1. **Load** - reads `resume.md` as plain text
2. **Prompt** - sends a two-part message to Claude:
   - A detailed **system prompt** specifying a full design system (CSS custom properties, light/dark mode, print stylesheet), 10 named page regions (sticky nav, hero, skills pills, vertical timeline, tabbed presentations, filtered publications, etc.), and all required vanilla JS behaviors - plus a strict instruction to preserve every word and link unchanged
   - A **human message** delivering the raw Markdown content
3. **Write** - strips any accidental code fences from the response and saves the result to `index.html`

### Why the system prompt is designed this way

Front-loading all architectural constraints - section IDs, ARIA roles, responsive breakpoints, print media rules, JS interaction patterns - into the system message means Claude can produce a production-quality, fully integrated page in a single pass with no follow-up iteration. The separation between system (structure/design) and human (content) messages also reinforces the content-preservation constraint at the model level.

---

## Output

A ~74 KB, fully self-contained `index.html` including:
- CSS design system with light and dark mode (CSS custom properties, no frameworks)
- Sticky frosted-glass nav with scroll-spy and mobile hamburger menu
- Animated hero header, skill pill badges, vertical experience timeline with accordions
- Tabbed presentations section and filterable publications list
- Print stylesheet that expands all accordions, removes UI chrome, and reformats to single column

---

## Cost Estimate

Using Claude Sonnet 4.6 on AWS Bedrock (pay-per-token, no subscription):

| | Tokens | Rate | Cost |
|---|---|---|---|
| Input (system prompt + resume) | ~5,100 | $3 / MTok | ~$0.02 |
| Output (full HTML page) | ~23,500 | $15 / MTok | ~$0.35 |
| **Total** | | | **~$0.37** |

---

## Time & Cost Savings

Building the equivalent page manually - sticky nav, vertical timeline, tabbed UI, publication filter, dark mode, print CSS, accessibility markup - would take a skilled front-end developer **8–12 hours**, or roughly **$800–$1,500** at typical contractor rates.

This script produces equivalent output for **~$0.37 in about 4 minutes**. The one-time upfront cost is the ~1 hour invested in writing the system prompt, which is reusable across any Markdown resume.

| Approach | Time | Cost |
|---|---|---|
| Manual front-end development | 8–12 hrs | $800–$1,500 |
| This script | ~4 min | ~$0.37 |

---

## Setup (Windows Only)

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

AWS credentials must be configured via one of the following methods:

**Option A: Environment Variables (Recommended for CI/CD)**
```bash
$env:AWS_ACCESS_KEY_ID = "your-access-key"
$env:AWS_SECRET_ACCESS_KEY = "your-secret-key"
$env:AWS_DEFAULT_REGION = "us-east-1"
```

**Option B: Credentials File (~/.aws/credentials)**
```ini
[default]
aws_access_key_id = your-access-key
aws_secret_access_key = your-secret-key
region = us-east-1
```

**Option C: IAM Role (if running on AWS infrastructure)**
No configuration needed; AWS SDK will use the instance role.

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

Open `md-html.py` and change the `ACTIVE_THEME` variable (line 23):

```python
# Theme selection: "retro", "modern", or "minimal"
ACTIVE_THEME = "retro"
```

Then run the script. The chosen theme's system prompt will style the HTML according to its design system.