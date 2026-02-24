import importlib.util
import inspect
import shutil
import sys
from types import SimpleNamespace
from unittest import mock

import pytest


@pytest.fixture(autouse=True, scope="session")
def add_doctest_context(doctest_namespace):  # noqa: PT004
    from statemachine import State
    from statemachine import StateMachine
    from statemachine.utils import run_async_from_sync

    class ContribAsyncio:
        """
        Using `run_async_from_sync` to be injected in the doctests to better integration with an
        already running loop, as all of our examples are also automated executed as doctests.

        On real life code you should use standard `import asyncio; asyncio.run(main())`.
        """

        def __init__(self):
            self.run = run_async_from_sync

    doctest_namespace["State"] = State
    doctest_namespace["StateMachine"] = StateMachine
    doctest_namespace["asyncio"] = ContribAsyncio()


def pytest_ignore_collect(collection_path, config):
    if "django_project" in str(collection_path):
        if importlib.util.find_spec("django") is None:
            return True

    if sys.version_info >= (3, 10):  # noqa: UP036
        return None

    if "django_project" in str(collection_path):
        return True


@pytest.fixture(scope="session")
def has_dot_installed():
    return bool(shutil.which("dot"))


@pytest.fixture()
def requires_dot_installed(request, has_dot_installed):
    if not has_dot_installed:
        pytest.skip(f"Test {request.node.nodeid} requires 'dot' that is not installed.")


def pytest_collection_modifyitems(config, items):
    if importlib.util.find_spec("pytest_asyncio") is not None:
        return

    for item in items:
        func = getattr(item, "function", None)
        if func is not None and inspect.iscoroutinefunction(func):
            item.add_marker(pytest.mark.skip(reason="pytest-asyncio is not installed"))


@pytest.fixture()
def mocker(request):
    patches = []

    def patch(*args, **kwargs):
        p = mock.patch(*args, **kwargs)
        patched = p.start()
        patches.append(p)
        return patched

    def spy(obj, name):
        original = getattr(obj, name)
        calls = mock.Mock(wraps=original)

        def wrapper(*args, **kwargs):
            return calls(*args, **kwargs)

        wrapper.__name__ = getattr(original, "__name__", name)
        wrapper.__qualname__ = getattr(original, "__qualname__", name)
        wrapper.__doc__ = getattr(original, "__doc__", None)
        wrapper.__module__ = getattr(original, "__module__", None)
        wrapper.__signature__ = inspect.signature(original)
        wrapper.is_coroutine = getattr(original, "is_coroutine", False)  # type: ignore[attr-defined]
        setattr(obj, name, wrapper)
        return calls

    def stop_all():
        for p in reversed(patches):
            p.stop()

    request.addfinalizer(stop_all)
    return SimpleNamespace(Mock=mock.Mock, call=mock.call, patch=patch, spy=spy)
