# Lesson 2 · Declarative Automation Bundles

**Time:** 3 h · **You will be able to:** describe jobs and pipelines in files, and deploy the same code to development and production.

---

## 1. Why this matters

Bundles (formerly **Databricks Asset Bundles**) are how Databricks projects are versioned and
deployed. They are on the DP-750 and both Databricks data engineer exams.

## 2. The idea

A bundle is a folder with code, YAML that declares the resources, and **targets**.

```text
bundle/
├── databricks.yml        name, variables, targets, include
├── resources/*.yml       jobs, pipelines, schemas, volumes, dashboards...
└── src/                  notebooks and Python files
```

The course's [bundle](../bundle/databricks.yml) has this shape, with TODOs for you.

## 3. Step by step

### 3.1 Variables and targets
```yaml
variables:
  catalog:
    default: workspace
targets:
  dev:
    default: true
    mode: development
    workspace: { host: https://<workspace-url> }
  prod:
    mode: production
    workspace:
      host: https://<workspace-url>
      root_path: /Workspace/Shared/.bundle/${bundle.name}/${bundle.target}
    variables: { catalog: prod }
    run_as: { service_principal_name: <application id> }
```
Resources use `${var.catalog}` and refer to each other with `${resources.pipelines.<key>.id}`.

### 3.2 The commands
```bash
databricks auth login --host https://<workspace-url>
databricks bundle validate -t dev
databricks bundle deploy -t dev
databricks bundle run -t dev orders_job
databricks bundle destroy -t dev
```

### 3.3 What the two modes change
| `mode: development` | `mode: production` |
|---|---|
| resource names get `[dev <you>]` | names as written |
| schedules and triggers paused | active |
| pipelines in development mode | pipelines must not be in development mode |
| quick, personal iteration | checks the Git branch if declared; run as a service principal |

So twenty engineers can deploy the same bundle to one dev workspace without colliding.

### 3.4 Starting from what exists
```bash
databricks bundle init                                        # from a template
databricks bundle generate job --existing-job-id 123          # from a job built in the UI
databricks bundle deployment bind <key> <resource-id>         # manage it from now on
```

### 3.5 In CI
The [example workflow](../github_actions/databricks-bundle.yml) tests, deploys to dev on a pull
request and to prod on `main`, using federated identity.

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| hard coded catalog, paths or ids | variables and resource references |
| editing a deployed job in the UI | the next deploy overwrites it; change the YAML |
| prod running as a person | `run_as` a service principal |
| secrets in variables | secret scopes |
| deploying prod from a feature branch | declare the branch and use the pipeline |

## 5. Recap
- One definition, several targets; validate, deploy, run.
- Development mode isolates you; production mode protects everyone else.

## 6. Check yourself
1. Why are schedules paused in development mode?
2. How does a job refer to the pipeline defined in the same bundle?
3. What happens to manual UI changes at the next deploy?

<details><summary>Answers</summary>

1. So personal copies do not all run on a timer.
2. `${resources.pipelines.<key>.id}`.
3. They are overwritten.
</details>

## 7. Practice
Complete the TODOs in [`bundle/`](../bundle/resources/orders.job.yml), validate, deploy to Free
Edition and run it. Break the YAML on purpose and read the error.
