import importlib
import os

from ymcore import key_config


def test_api_key_file_reload_is_dynamic_and_preserves_environment_fallback(tmp_path, monkeypatch):
    path = tmp_path / "api_keys.env"
    monkeypatch.setenv("YM_API_KEYS_FILE", str(path))
    monkeypatch.setenv("NVIDIA_API_KEY", "nvidia-from-environment")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-from-environment")
    module = importlib.reload(key_config)

    path.write_text("NVIDIA_API_KEY=nvidia-file-one\nGEMINI_API_KEY=\n", encoding="utf-8")
    changed = module.refresh_api_keys()
    assert changed == {"NVIDIA_API_KEY"}
    assert os.environ["NVIDIA_API_KEY"] == "nvidia-file-one"
    assert os.environ["GEMINI_API_KEY"] == "gemini-from-environment"
    assert module.key_status() == {"NVIDIA_API_KEY": True, "GEMINI_API_KEY": True}

    path.write_text("NVIDIA_API_KEY=nvidia-file-two\nGEMINI_API_KEY=gemini-file\n", encoding="utf-8")
    changed = module.refresh_api_keys()
    assert changed == {"NVIDIA_API_KEY", "GEMINI_API_KEY"}
    assert os.environ["NVIDIA_API_KEY"] == "nvidia-file-two"
    assert os.environ["GEMINI_API_KEY"] == "gemini-file"
    assert module.key_status() == {"NVIDIA_API_KEY": True, "GEMINI_API_KEY": True}

    path.write_text("NVIDIA_API_KEY=\nGEMINI_API_KEY=\n", encoding="utf-8")
    module.refresh_api_keys()
    assert module.key_status() == {"NVIDIA_API_KEY": True, "GEMINI_API_KEY": True}
    assert os.environ["NVIDIA_API_KEY"] == "nvidia-from-environment"
    assert os.environ["GEMINI_API_KEY"] == "gemini-from-environment"
