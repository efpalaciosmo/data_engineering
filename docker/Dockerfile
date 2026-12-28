# The course toolbox: everything the lessons, exercises, labs and projects need.
# Built with podman (docker works too):  make image   then   make box
FROM docker.io/library/python:3.12-slim

ARG DATABRICKS_CLI_VERSION=1.33.0
ARG TERRAFORM_VERSION=1.17.3
ARG BICEP_VERSION=0.50.24

# Java 21 for Spark, psql for project 2, the rest for daily work.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      openjdk-21-jre-headless postgresql-client make git curl unzip less procps vim-tiny \
 && rm -rf /var/lib/apt/lists/* \
 && ln -s "/usr/lib/jvm/java-21-openjdk-$(dpkg --print-architecture)" /opt/java

# Databricks CLI (modules 10, 13), Terraform and Bicep (module 13). Checksums are verified
# where the publisher ships a SHA256SUMS file.
RUN set -eu; cd /tmp; arch="$(dpkg --print-architecture)"; \
    gh=https://github.com/databricks/cli/releases/download/v${DATABRICKS_CLI_VERSION}; \
    dbx=databricks_cli_${DATABRICKS_CLI_VERSION}_linux_${arch}.tar.gz; \
    curl -fsSLO "$gh/$dbx"; curl -fsSLO "$gh/databricks_cli_${DATABRICKS_CLI_VERSION}_SHA256SUMS"; \
    grep " $dbx\$" databricks_cli_${DATABRICKS_CLI_VERSION}_SHA256SUMS | sha256sum -c -; \
    tar -xzf "$dbx" -C /usr/local/bin databricks; \
    tf=https://releases.hashicorp.com/terraform/${TERRAFORM_VERSION}; \
    zip=terraform_${TERRAFORM_VERSION}_linux_${arch}.zip; \
    curl -fsSLO "$tf/$zip"; curl -fsSLO "$tf/terraform_${TERRAFORM_VERSION}_SHA256SUMS"; \
    grep " $zip\$" terraform_${TERRAFORM_VERSION}_SHA256SUMS | sha256sum -c -; \
    unzip -q "$zip" terraform -d /usr/local/bin; \
    bicep_arch=$([ "$arch" = amd64 ] && echo x64 || echo "$arch"); \
    curl -fsSL -o /usr/local/bin/bicep "https://github.com/Azure/bicep/releases/download/v${BICEP_VERSION}/bicep-linux-${bicep_arch}"; \
    chmod +x /usr/local/bin/bicep; rm -rf /tmp/*

COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /uvx /bin/

# The Python environment lives outside /workspace, so the .venv of the mounted repo does not shadow it.
ENV JAVA_HOME=/opt/java \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1 \
    DE_SITE_HOST=0.0.0.0 \
    PATH=/opt/venv/bin:$PATH

WORKDIR /workspace
COPY pyproject.toml uv.lock .python-version ./
COPY src ./src
RUN uv sync --locked --no-cache --all-extras --all-groups

# Download the Delta jars at build time, so the first session starts fast and works offline.
RUN python -c "from de_course.spark import get_spark; get_spark('warmup').stop()"

EXPOSE 8000 8888 4040
CMD ["bash"]
