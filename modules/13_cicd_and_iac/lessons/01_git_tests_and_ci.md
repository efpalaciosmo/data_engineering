# Lesson 1 · Git, tests and continuous integration

**Time:** 3 h · **You will be able to:** work in branches, run checks on every pull request and deploy without stored passwords.

---

## 1. Why this matters

"It works in my notebook" is not a deployment. Teams expect to review data code like any other
software, and interviews ask how a change reaches production.

## 2. The idea

```text
branch ──> pull request ──> CI: lint, tests, validate ──> review ──> merge ──> deploy to test ──> approve ──> prod
```

| Word | Meaning |
|---|---|
| continuous integration | every change is checked automatically before merging |
| continuous delivery | every merged change is ready to deploy, with one approval |
| continuous deployment | it deploys by itself |
| environment | an isolated copy (workspace, catalog, resources) with its own settings |

Rules: production is changed only by the pipeline; the same code goes to every environment and only
configuration differs; secrets never enter the repository.

## 3. Step by step

### 3.1 The daily Git loop
```bash
git switch -c feature/dedup-orders
# edit, then run the checks locally
uv run ruff check . && uv run pytest
git add -p                      # review what you are committing, piece by piece
git commit -m "Deduplicate orders by latest update"
git push -u origin HEAD
gh pr create                    # or open it in the web interface
```
Small pull requests get real reviews. If `main` moved, `git rebase main` on your own branch; never
rewrite history that others already pulled.

### 3.2 A minimal workflow
This course's own `.github/workflows/ci.yml` is a working example. The core:

```yaml
on:
  pull_request:
  push:
    branches: [main]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with: { distribution: temurin, java-version: "21" }
      - uses: astral-sh/setup-uv@v10.4.2
      - run: uv sync --locked          # fails if the lock file is out of date
      - run: uv run ruff check .
      - run: uv run pytest -q
```
Then protect `main`: require the check and one review.

### 3.3 Logging in without secrets
With **workload identity federation**, GitHub gives the job a short-lived signed token stating the
repository, branch or environment. Azure and Databricks trust that statement and return an access
token. There is no password to leak or rotate.

```yaml
permissions:
  id-token: write
  contents: read
# Azure
- uses: azure/login@v2
  with:
    client-id: ${{ vars.AZURE_CLIENT_ID }}
    tenant-id: ${{ vars.AZURE_TENANT_ID }}
    subscription-id: ${{ vars.AZURE_SUBSCRIPTION_ID }}
```
For Databricks, set `DATABRICKS_AUTH_TYPE: github-oidc`, `DATABRICKS_HOST` and
`DATABRICKS_CLIENT_ID` of a service principal that has a federation policy.

### 3.4 Gates for production
A GitHub **environment** named `prod` with required reviewers makes the deploy job wait for a person,
and can restrict which branch may use its identity.

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| committing `.env`, tokens or data | `.gitignore`, secret scanning; a leaked secret must be **rotated**, deleting the commit is not enough |
| tests that need the cloud on every PR | unit tests run locally; cloud tests in a later stage |
| deploying from a laptop | only the pipeline deploys prod |
| notebooks committed with output | clear output: it can contain data |
| long lived branches | merge small and often |

## 5. Recap
- Branch, check, review, merge, deploy; configuration varies, code does not.
- Federated identity instead of stored secrets.

## 6. Check yourself
1. A token was committed and then removed in the next commit. Is it safe?
2. What does `uv sync --locked` protect against?
3. Who should be able to change a production job?

<details><summary>Answers</summary>

1. No: it is in history. Revoke it.
2. CI installing different versions from the ones you tested.
3. The deployment identity, through the pipeline.
</details>

## 7. Practice
Add a test and a lint rule to one of your projects, and a workflow that runs them on a pull request.
