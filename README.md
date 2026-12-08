# Linked-In AI — setup (about 15 minutes)

## 0. Prerequisites
- VS Code with the **Claude Code** extension, signed in.
- Python 3 (for the metrics report). Check: `python3 --version` (Windows: `py --version`).

## 1. Put these files in your folder
Unzip so that `CLAUDE.md`, `.mcp.json` and `.claude/` sit directly inside **Linked-In AI**.
Then in VS Code: File → Open Folder → **Linked-In AI**, and open the Claude Code panel.
(Hidden folders: `.claude` and `.mcp.json` start with a dot; enable "show hidden files" if you don't see them.)

## 2. Install the LinkedIn skills (in the Claude Code panel)
```
/plugin marketplace add sergebulaev/linkedin-skills
/plugin install linkedin-skills@linkedin-skills
```
Optional second humanizer pass with voice calibration:
```
/plugin marketplace add blader/humanizer
```
(If that marketplace command fails, clone it instead:
`git clone https://github.com/blader/humanizer.git ~/.claude/skills/humanizer`)

## 3. Connect the MCP servers
`.mcp.json` already declares two servers for this folder:
- **rss-feed** — keyless news/RSS search (no account needed)
- **zernio** — LinkedIn publishing, scheduling, comment replies and analytics (official LinkedIn API)

Steps:
1. Create a Zernio account at zernio.com and connect your LinkedIn personal profile there
   (first 2 connected accounts are free; you pay per API usage).
2. In the Claude Code panel run `/mcp`, select **zernio**, and complete the OAuth sign-in in the browser.
3. `/mcp` should show both servers as connected.

## 4. Teach it your voice
Paste 3–5 posts or emails you wrote yourself into `voice/samples.md`. This matters more than anything else
for a human tone. Then run, once, in the panel: "Use the linkedin-skills Interviewer to build my Story Bank."

## 5. Daily / weekly use
| Command | What it does |
|---|---|
| `/linkedin-news [focus]` | Scans telco + cyber news (72h), saves `news/<date>.md`, proposes 3 angles |
| `/linkedin-draft <angle#/URL/notes> [EN/ES/BI]` | Drafts → Post Audit → Humanizer, saves to `drafts/` |
| `/linkedin-schedule <draft> [time]` | Best-time slot, shows final text, schedules only after your "yes" |
| `/linkedin-replies` | Drafts replies to new comments; posts only the ones you approve |
| `/linkedin-metrics [days]` | Pulls per-post analytics into `metrics/posts.csv`, builds `metrics/report.html` |
| `/linkedin-week` | Plans next week from news + what performed |

To approve a draft, change `status: draft` to `status: approved` in its file (or tell Claude "approved").

## Safety built in
- `.claude/settings.json` makes Claude Code ask before every publish, schedule, reply or like.
  Read-only tools (news, analytics, reading comments) run without prompting.
- `CLAUDE.md` forbids customer names, pricing, deal info and Ericsson-internal content unless you supply it as public.
- No scraping: everything goes through LinkedIn's official API via Zernio, to protect your account.

## Alternatives to Zernio
- **Publora** — native in linkedin-skills (free 15 posts/month). Analytics only through its connector.
- **Postiz** (open source, self-host) — scheduling + analytics, but no comment replies via MCP.
If you switch, update `.mcp.json` and the tool names in `.claude/settings.json`.
