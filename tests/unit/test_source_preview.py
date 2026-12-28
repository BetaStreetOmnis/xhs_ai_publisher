from pathlib import Path
import subprocess
from unittest.mock import patch

import pytest

from scripts.start_desktop import prepare_runtime


def test_start_installs_once_and_retries_failed_updates(tmp_path):
    requirements = tmp_path / "requirements.txt"
    requirements.write_text("example==1")
    with patch("scripts.start_desktop.subprocess.run") as run:
        def fake_install(command, **kwargs):
            if command[1:3] == ["-m", "venv"]:
                Path(command[-1]).mkdir(parents=True)
        run.side_effect = fake_install
        python = prepare_runtime(tmp_path)
        assert run.call_count == 2
        assert run.call_args_list[0].args[0][1:3] == ["-m", "venv"]
        assert run.call_args.args[0][1:3] == ["-m", "pip"]
        assert run.call_args.kwargs["check"] is True
        python.parent.mkdir(exist_ok=True, parents=True)
        python.touch()
        run.reset_mock()
        assert prepare_runtime(tmp_path) == python
        run.assert_not_called()
        requirements.write_text("example==2")
        run.side_effect = subprocess.CalledProcessError(1, "pip")
        with pytest.raises(subprocess.CalledProcessError):
            prepare_runtime(tmp_path)
        run.side_effect = None
        assert prepare_runtime(tmp_path) == python
        assert run.call_count == 2
        assert Path(run.call_args.args[0][-1]) == requirements
