import os
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import data, models  # noqa: E402


@pytest.fixture(scope="session")
def raw():
    return pd.read_csv(data.LOG_PATH)


@pytest.fixture(scope="session")
def clean(raw):
    return data.clean_log(raw)[0]


@pytest.fixture(scope="session")
def items():
    return data.check_items(pd.read_csv(data.ITEMS_PATH))


@pytest.fixture(scope="session")
def bundle(clean):
    return models.train(clean)
