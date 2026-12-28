"""Root pytest fixtures shared by every module."""

import pytest


@pytest.fixture(scope="session")
def spark():
    from de_course.spark import get_spark

    session = get_spark("de-course-tests")
    yield session
    session.stop()
