# Lab 05 · Git integration, deployment pipelines and monitoring

1. Create a new empty private GitHub repo (keep it separate from this course repo) and connect workspace `de-course-dev` to it via **Workspace settings →
   Git integration** (GitHub needs a fine-grained token with contents read/write for that repo).
   Commit all items. Inspect how a notebook, a pipeline and a lakehouse are serialized.
2. Change the notebook in the workspace, commit; then change it in GitHub, and **Update** the workspace.
   Create a conflict on purpose and resolve it.
3. **Branch out** to a new workspace `de-course-feature-x` from the source control panel.
4. Create a **deployment pipeline** with Development / Test / Production stages, assign `de-course-dev`
   to Development, deploy to Test. Add a **deployment rule** so the notebook's default lakehouse in
   Test points to the Test lakehouse. Use a **variable library** for a source path that differs per stage.
5. **Monitoring:** find the pipeline and notebook runs from lab 02 in the Monitoring hub; open a Spark
   application's monitoring page and identify the longest stage. Enable **workspace monitoring** and run
   a KQL query over the logs, e.g. failed operations in the last day.
6. Write down: when you would use git + `fabric-cicd` from GitHub Actions instead of deployment
   pipelines (module 13), and how you would keep secrets out of the repo.
