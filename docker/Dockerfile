# Local "mini platform": Python + Java 21 + Spark 4 + Delta + JupyterLab.
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends openjdk-21-jre-headless procps make git \
 && rm -rf /var/lib/apt/lists/*
ENV JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64

WORKDIR /workspace
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir -e ".[dev]"

# Warm the Delta jars cache so the first session starts fast.
RUN python -c "from de_course.spark import get_spark; get_spark('warmup').stop()" || true

EXPOSE 8888 4040
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--no-browser", "--allow-root", "--IdentityProvider.token="]
