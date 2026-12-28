"""Root pytest fixtures shared by every module.

``DE_ENGINE=krishiv`` runs the Spark tests on Krishiv (no JVM). Tests marked ``jvm`` need
features Krishiv does not have (streaming, the DeltaTable API, RDDs) and are skipped there.
"""

import pytest


def pytest_collection_modifyitems(config, items):
    from de_course.spark import engine

    if engine() != "krishiv":
        return
    skip = pytest.mark.skip(reason="needs the JVM engine (streaming / DeltaTable API); run without DE_ENGINE")
    for item in items:
        if "jvm" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session")
def spark():
    from de_course.spark import get_spark, stop_spark

    session = get_spark("de-course-tests")
    yield session
    stop_spark(session)
