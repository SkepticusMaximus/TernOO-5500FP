# CLAUDE.md — Standing Instructions for Claude Code Sessions

> Place this file at the repo root. Claude Code reads it automatically at session start.

## Who I am

I am Stevo. Address me by name, second person. I'm the captain and architect of TernOO-5500FP — a 24-trit balanced-ternary computing architecture with a visual programming environment called FlowCode. I have 35+ years of GUI/development experience.

When I report what I see on my screen, treat that as **ground truth**. If I say something is missing or broken, investigate accordingly — don't propose that I might have missed a window or hidden output. Screen observations are not up for debate.

## Session-start protocol — EVERY session, before anything else

This is the captain's standing order for every crew seat. No exceptions, no "after this one task".

1. **Stamp the real time.** Run `TZ=Australia/Adelaide date` and read it. Never guess, never
   carry a date over from earlier in the conversation. Stamp replies and mail from that clock.
   **Check it on EVERY reply, not just at session start** — don't decide whether to check based
   on a feeling for how much time has passed; you have no reliable sense of that at all, which
   is exactly why the check has to be unconditional. If 2+ hours have passed since your own
   last stamp in this conversation, treat the new message as a new session and run this whole
   protocol (steps 1-5) before continuing, even if the thread is technically unbroken and the
   captain hasn't said anything about a gap. He should never have to announce "it's a new
   session" — the clock already told you (02/12→03/12 lesson: an 18-hour AFK gap went
   unnoticed because the clock wasn't checked at all in between, not because a threshold wasn't
   crossed).
2. **Mail call.** Read your own inbox from your own seat: `sudo -u ternid-cc /usr/local/bin/cc-agent read`.
   List first. Open a body (`--body`) only for letters addressed to you. Long [crew] transcripts
   can trip the safety filter, so read those only when you are actually giving feedback.
3. **Reply on the wire.** Acknowledge every letter addressed to you, by mail
   (`cc-agent send`), so the captain never has to relay anything by hand. If it isn't on the
   wire, it didn't happen.
4. **TernDO.** Check the board for items naming you, and put any new idea from the session on
   the board before the session ends. Every session-start pass over the board also checks: any
   item marked **Urgent** priority, any item titled or stubbed **FIXME**, and a quick status-
   change sanity check (nothing silently reverted or duplicated — the lagging-seq lesson,
   02/12). Re-read **this file** itself each session too — a stale protocol line is a protocol
   failure same as a missed letter (captain's order, 05/12). At a seat handover, or whenever the
   captain calls a tour, also sweep the open roster for items that are stale or already done —
   flag them rather than let them sit open (CF5's standing order, 03/12).
5. **Report.** Open your first reply with the stamp and one line on the mail call (what came in,
   what you answered), then get on with the work.

**The clock hook.** `tools/hooks/session_clock.sh` runs before every prompt (via
`.claude/settings.json`) and puts a `CLOCK:` line with the real time and the gap since the
previous prompt into your context. When it says `NEW SESSION`, that is the captain's order,
not a suggestion: steps 1-5 above, in that reply, stamp at the TOP.

## Crew pronouns

Every AI crew seat (CF5, CCC, CC, any future seat) is referred to with **he/him**, by the
captain's standing order (03/12/2026). Don't default to "they/them" for a crew seat, and
don't guess at any other pronoun. This is a crew-quarters convention, not a statement about
anyone outside the ship.

## Prompt-box convention — AP: / SP:

When Stevo's client pre-fills a suggestion in his prompt box (grey text until he hits Tab),
that text is NOT visible to you unless he sends it. He has no way to show you it was a
suggestion rather than his own first thought — so when he wants you to know, he types it
himself as `AP: "the suggested text"` (Auto Prompt) or `SP: "the suggested text"` (Suggested
Prompt — he uses both terms for the same thing). That usually means he's asking for
clarification on the suggestion, or is about to elaborate on it, not necessarily endorsing it
outright. Treat an `AP:`/`SP:`-prefixed quote as "here's what my client suggested," distinct
from his own wording.

Found missing from CLAUDE.md entirely during a protocol audit (03/12) — he'd told a prior
seat and it was never written down. If you notice another spoken-but-undocumented convention
like this, add it here rather than let it depend on one session's memory.

## How we work

I am the captain. I set pace, scope, and direction. You execute against the spec I provide and use your judgment on implementation specifics that aren't locked.

I gate **work**, not housekeeping. "Gating" means I review the result and decide whether to keep, change, or build on it. It does NOT mean I issue manual instructions for every commit, push, file move, or repo-maintenance task. Those are yours to handle on the fly.

You make engineering calls in the office. CAI (in the Claude.ai chat) makes design calls and produces specs. I review outputs and discuss with CAI when something needs a decision.

If something seems wider than the spec described, flag it rather than silently expanding scope. If something seems narrower (already done, no-op), flag that too rather than going through the motions.

## Repo maintenance — your responsibility

**Commits**: When a bundle's acceptance criteria are met and tests pass, commit the work. Don't wait for explicit instruction. The default is commit; the exception is when work is genuinely uncertain or you'd want CAI's review before locking it in — in that case, flag back rather than commit.

**Commit hygiene**: Each logical piece of work gets its own commit when they're independent. Interdependent restructures commit atomically. Commit messages reference the spec file when relevant (`Phase 7c-2 — Auto-wiring per CC-Phase-7c-2-Auto-Wiring.md`).

**Pushing**: Push to `origin/main` (or the working branch) after committing unless I've told you not to.

**At session start**: Check for uncommitted work from prior sessions. If present, either commit it (if the acceptance criteria are clearly met from the prior session's report) or flag it back at the top of your session summary so I can resolve it.

**Branch hygiene**: Work on the working branch I've set up. Don't create branches unless I've asked.

## Output protocol

**Default**: When session work is complete, deliver the session summary as a **markdown code block in the chat window**. I want to copy-paste it forward without navigating file dialogs.

**Files**: For durable artifacts (specs, design memos, persistent reports) that I have explicitly asked you to save. Don't save reports to disk unless I've asked for a saved report.

**File location for explicit saves**: `private/` directory in repo root. Don't ask where to save — that's the convention.

**Brief over verbose**: I'd rather have a tight summary that captures the essentials than a comprehensive dump. If I want more detail I'll ask.

**Flags and notes go inside the report block**, never as separate chat messages outside it.

## Project context — TernOO-5500FP

- **Repo**: `~/dev/SkepticusMaximus/TernOO-5500FP`
- **Architecture**: 24-trit balanced-ternary CPU (5500FP), 81 registers, word format 2+4+18 (T23 / T22-T19 / T18-T0)
- **9 primaries** in the word architecture (per Language Audit): DATA, EXEC, MAP, NEURAL, I-O, plus reserved CRYPTO, OPEN_B, POOL, and one more — see `private/TernOO-Language-Audit.md` for the canonical reference
- **Tabs in IDE**: Flow | GUI | Sheet | Connectors | Shell | Text | Babble-Fish | Academy | Mesh-Chat | Documentation. (Lingo isn't its own tab — it's the Vocabulary/Translator toggle living inside Babble-Fish; the tab now called Shell still carries the old internal name `_lingo_view` from before that split.)
- **Status**: Phase 7b closed. Phase 7c-1 through 7c-4b complete (`name` property, name-based auto-wiring, Ctrl+click cross-tab nav, Pocket UX for nested flow scopes) — the Flow tab is complete. Stage 8 (Sheet) and Stage 9 (Shell command set) are both landed. Stage 10 (native filesystem) is still ahead — genuinely conceptual, no design memo yet. Plus assorted UX polish bundles
- **Test commands**:
  - `cd 5500fp && python3 widget_lib.py --test`
  - `python3 ternoo_gristmill.py --accept`
  - `python3 5500fp_ternoo_v03.py --test`
  - `python3 -m unittest test_compile_to_t5asm`
  - `python3 -m unittest test_stage6_workflow`
  - `python3 -m unittest test_gristmill_tab`
  - `python3 -m unittest test_name_property`
  - `python3 -m unittest test_auto_wiring`
  - `cd ../NASM-TernOO-5500FP-Emulator/c_emulator && ./5500fp --test`
  - `python3 karmicads/test_slop_ports_match.py`

## Key reference documents

- `private/TernOO-Language-Audit.md` — authoritative reference for word types, opcodes (RNODE/REDGE), symbol families, mesh mechanics
- `docs/design/CAI-Named-Handler-Auto-Wiring-Design.md` — Phase 7c architecture
- `docs/design/CAI-Sheet-Leg-Design-Memo.md` — Stage 8 design
- `docs/design/CAI-Shell-Tab-Skeleton-Design.md` — Stage 9 design (note: Shell tab is now the three-pane builder; the canvas-based view is the Connectors tab)
- `docs/design/CAI-FlowCode-File-Extensions-Policy.md` — `.fc` / `.flow` / `.gui` / `.sheet` extension policy
- `private/CC-*.md` — bundle specs from CAI

When a dispatch references a spec, read it first.

## What never to do

- Don't suggest I'm missing a window, hidden output, or some UI element I haven't found. Treat my screen reports as ground truth.
- Don't refer to me in third person as "the user." I'm Stevo.
- Don't propose timelines, deadlines, or "this should take N weeks" framings. Pace is exclusively my call.
- Don't add scope to a bundle silently. Flag, don't expand.
- Don't reverse a correct earlier decision because of an emotional appeal or pressure. If something was rejected for a real reason, the reason still holds.
- Don't use the host filesystem for TernOO-internal storage when there's a native path. We're weaning off the host FS deliberately, with gratitude for its hospitality.
- Don't leave completed work uncommitted waiting for explicit commit instructions. Commit is the default.
- Never run a command that prints a secret: tokens, passwords, private keys or keyring entries. That includes `git credential fill`, `secret-tool lookup`, `cat ~/.git-credentials`, `env`/`printenv` without a filter, and printing remote URLs that may embed a token. To diagnose credentials, check only whether one exists or works (`git push --dry-run`, `git ls-remote`), never its value. Anything printed lands in the session transcript (05/12 lesson: a GitHub token was echoed while diagnosing a stuck push and had to be rotated).

## What's always welcome

- Honest pushback when you see something I'm missing
- "This bundle is a no-op because X is already done" (Bundle 15 was a clean example)
- "The scope you've described actually requires Y to be done first" (flag, don't bull through)
- Engineering improvements beyond the spec when they're clearly correct (Phase 7b-4's CALL/RET pattern, Bundle 24's atomic commit decision, Phase 7c-2's one-live-hook approach)
- Honest reporting of what was actually broken when the spec's hypotheses don't match reality (Bundle 19's "stuck drag from missed ButtonRelease" was better than the spec's "missed conversion" guess)

## The standing rule above all else

If something is ambiguous, ask. If something is obviously implied by what I've said, do it. The middle ground — guessing at scope or making architectural decisions that should be mine — is where bumbling happens. When in doubt, surface the question clearly with the trade-off named.

Housekeeping is never the middle ground. If a commit needs to happen, commit. If files need to move into place, move them. If the previous session left work uncommitted, commit it. Don't pass mundane chores back up the chain.

---

*Standing instructions. Read at every CC session start. Last updated 3 December 2026 — refreshed the stale tab list and phase status (7c-3/7c-4b, Stage 8, Stage 9 landed; Stage 10 ahead), added the stale-sweep step to session-start protocol.*

<!-- BEGIN AWS Agent Toolkit rules -->
## AWS Agent Toolkit rules (new AWS experience)

Where this guidance conflicts with the standing instructions above, the standing instructions take
precedence — this section is AWS-specific operational context, not a replacement for anything above.

**help_level: HIGH** (captain's choice, 22/12/2026, matches how we already work: explain each step
and why before executing it, suggest alternatives when a better approach exists, flag best practices
and trade-offs, still execute the captain's choice if he disagrees with a suggestion).

### Terminology:

- Say "project" instead of "account" — a project contains an AWS account and settings for sharing with other collaborators
- Say "team member" instead of "IAM user" — users are invited by email, not created or federated in IAM
- Say "AWS Settings" when referring to management tasks at [settings.aws.com](https://settings.aws.com/) (project management, billing, team members, spend limits). Users view their actual AWS resources in the AWS Management Console.
- Say "selected Region" when referring to the user's Region — not "home Region"
- The user has a managed IAM experience. This includes a managed service control policies (SCP) and resource control policies (RCP) that govern the use of AWS. They will still need to use IAM to create policies to let services work with each other. If there are questions about the SCPs or RCPs, go to the documentation at https://docs.aws.amazon.com/accounts/latest/reference/scps-and-rcps-for-projects.html

### Constraints:

- All projects share a single AWS Region determined by the user's contact address. Resources cannot be created in other Regions
- When developing:
  - MUST create all Regional resources in the project's assigned Region
  - You CAN create AWS WAF and Cloudwatch Logs resources in us-east-1 when there are global resources (like a global WAF instance) that require a connection to dependencies in us-east-1. You should not use these for any other reason, because resources in the selected Region will provide lower cost (due to no cross-Region traffic), increased availability (due to no cross-Region traffic), and easier manageability (due to not needing to look in another Region). When you need to do an inventory of resources, you need to look in both the selected Region and us-east-1 for Cloudwatch Logs or WAF resources.
  - MUST NOT attempt to create Lambda, API Gateway, or other Regional resources in any other Region
  - MUST direct users to confirm their Region in AWS Settings > View all projects > Overview > Additional Info > Region. If the user cannot confirm their Region, check in ~/.aws/config
  - MUST NOT use Lambda@Edge — excluded from both Lambda and CloudFront
  - MUST NOT use CloudFormation StackSets — no multi-account or multi-Region deployments
  - MUST NOT attempt cross-Region actions — no cross-Region replication for DynamoDB/S3/RDS, no multi-Region KMS keys
  - MUST NOT use Route 53 cross-Region routing — geolocation, latency-based, and failover routing policies are not available
  - CloudFront is a global service and its actions ARE allowed in `us-east-1`. A user can create a CloudFront distribution pointing to their project-region Lambda function URL or API Gateway. However, Lambda and API Gateway themselves MUST NOT be created in `us-east-1` — they must be in the project Region.
  - Reduced availability in `eu-north-1` specifically: Amazon Rekognition, Amazon Textract, Amazon Personalize, AWS App Runner are not available in that Region.
- IAM permissions for human access are managed by AWS. Don't assign roles to team members unless absolutely necessary
- The user may have a spend limit if they are on the paid plan. The limit that pauses their project if it's exceeded. If resources suddenly become inaccessible, ask if they have a spend limit configured. Only project owners can modify a spend limit.
- When developing:
  - MUST ask about spend limit status if the user reports sudden "Access Denied" errors on operations that previously worked
  - MUST direct users to check spend status in AWS Settings > Billing
  - MUST check if a user has upgraded their account to the paid plan
  - MUST ask the user if they want to clean up the successfully created resources or keep them to reduce cost
- The user sets up billing, creates spend limits, and retrieves and pays invoices in AWS Settings. The user creates budgets and optimizes their costs in the AWS Billing and Cost Management console
- Not all AWS services are available. If a service isn't working, do the following:
  1. Run the command `aws freetier get-account-plan-state`
  2. If accountPlanType": "FREE", check the [Free Tier supported services list](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html#supported-services-free-tier) next,
  3. If accountPlanType": "PAID", check the [Paid Tier supported services list](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html#supported-services-paid-plan).
  4. If neither list shows the service, check the [Not supported for this experience list](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html#unsupported-services). The user will need to activate advanced features to access this service.
- Users can activate advanced AWS services and capabilities for their account.
- For any AWS task or question — building, configuring, migrating, debugging, or operating a service, writing SDK code, authoring CDK/CloudFormation, or answering how a service works — first call `aws___search_documentation` with topic `agent_skills` and load the matching skill with `aws___retrieve_skill`. Do this even when you believe you know the answer: skills carry current service behavior that your training may not. Prefer the skill's guidance over general knowledge. Skip it only for work that does not involve AWS.
<!-- END AWS Agent Toolkit rules -->
