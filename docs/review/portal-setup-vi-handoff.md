# Portal Setup VI — Task 2 GitHub publication handoff

## Completed by Codex

Review branch: `review/reproducible-project-20261211` in [the existing repository](https://github.com/abdela-mossa/azure-resume-job-matcher).

The public title/description is Emerald Resume Scanner & Job Matcher. Source is reconciled with accepted artifact hashes, organized by purpose, made deployment-configurable and supplied with MIT, owner-approved logo/architecture, original neutral hero artwork, synthetic verification files, migration/import tooling, Bicep and role guides. The original worktree/private records were preserved outside the public tree.

Owner approvals already received: MIT; final logo/main diagram; neutral photo replacement; preserve existing history and push sanitized review branch. **Do not ask those again.** Visibility is still private; repository name is unchanged. Live Azure is untouched. No main merge, Render deployment or Azure retirement was performed.

See [verification](verification.md), [source provenance](source-provenance.md) and [review status](publication-status.md). Distinguish local proof from the pending real-cloud proof. Do not claim a fresh Azure recreation passed.

## Remaining tasks — one subtask/window at a time

### 1. Owner review of branch and changed layout

**Why owner involvement:** merging changes the source consumed by external integrations. The tested code is on a review branch, not automatically production-approved.

Open GitHub > repository > branch selector > `review/reproducible-project-20261211`. Read README, architecture, Azure setup and the role guides; review the diff and license. Use the comparison link from Codex's final response. Verify the branch commit against the reported hash. Keep the repository name; a later rename needs a separate integration/link review.

**Expected:** the owner approves the review content or names a specific correction. No Azure check or business workflow repeat is needed.

### 2. Add public-safe screenshots, if desired

**Why:** browser automation could not produce reviewed screenshots, and old footage may include personal records. Do not fabricate them or use real résumé/contact content.

Use already retained, owner-reviewed Azure screenshots or recording frames showing synthetic records. Hide unrelated tabs, account details and private identifiers. Provide approved files for `docs/media/` with captions identifying the Azure view. Do not make a new submission or change Azure just to capture screenshots. The approved architecture image is sufficient if no safe screenshots are available.

**Expected:** owner-reviewed images with no credentials, member email, document content or private identifiers. The already approved architecture image can remain the only initial README image if the owner chooses.

### 3. Check repository consumers before merge

**Why:** source folders and entry paths changed. The existing deployed Azure ZIPs are unaffected, but a source-linked host may use root paths.

Inspect only existing integrations that consume **main** before merge. Existing deployed Azure ZIPs are unaffected by folder renaming. Check source-linked build/start paths against `web-app/` only where an integration actually consumes main. Render is not a supported deployment path in this guide; do not create or deploy a preview service. Any necessary consumer changes require their own approval. The GitHub workflow runs automated verification and does not deploy Azure.

**Expected:** no automatic production deployment or broken build is caused by a merge. If a consumer requires a setting change, prepare its exact change for owner approval rather than changing it silently. Render acceptance is not an intermediate requirement for this task.

### 4. Make the publication decision

**Why:** the repository is currently private. Public visibility exposes **all retained history**, including older personal path/email references and superseded assets; sanitized current files do not erase it.

Ask once for the concrete decision: retain private sharing, or approve making this repository public with the existing history. The earlier preserve-history/push approval is not approval to change visibility. If the owner wants history remediation instead, stop and prepare that separately; do not rewrite or force-push.

After branch/content/integration approval, the owner can create/review a pull request and merge through GitHub. Verify the resulting main commit and README. Change Settings > General > Danger Zone > visibility only after explicit visibility approval; do not rename, delete or transfer the repository.

**Expected:** recorded main commit and chosen visibility, accurate links and no unapproved deployment. If public, test the landing page from a signed-out session and verify cloning without owner credentials.

### 5. Optional real-cloud reproduction validation — separate scope

**Why:** Linux build and the generalized new-environment infrastructure/identity/network setup have not been run in a new subscription. The existing completed project is not a disposable test target.

Follow [Azure setup](../azure-setup.md) only if the owner explicitly approves a new scoped reproduction environment and associated cost. First run the Docker/Linux build/native import proof, then template what-if and manual identity/SQL/Boards/viewer/scanning setup. Do not repeat the owner's live acceptance just to publish source. A generalized recovery-lease helper remains to be reviewed for a reader's new environment before any practice switch; old owner-specific transition records must not be reused.

**Expected:** a bounded deployment record or an explicit statement that cloud-from-scratch verification is pending. Do not advertise one-click deployment or automatic failover.

### 6. Return to the post-project sequence

Record Task 2's final URL/commit/visibility, then proceed to the agreed portfolio/current-résumé tasks and separately approved preservation/retirement sequence. Backups and original lifecycle/hold obligations precede deletion. Do not reopen completed implementation or private historical receipt investigations.

## Short prompt

You are Emerald-Portal Setup VI. Continue Task 2 from the reviewed GitHub branch and this handoff. Reuse completed local/source evidence. Guide one remaining owner task at a time; start with branch/content review, not Azure setup. Do not repeat MIT, asset or preserve-history approvals. Do not change visibility, merge/deploy, rewrite history or retire Azure without the appropriate specific approval. Keep the live deployment operating and record actual outcomes.
