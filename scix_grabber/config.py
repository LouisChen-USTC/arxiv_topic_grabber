import os
from pathlib import Path

import yaml


_CONFIG_PATHS = [
    Path("config.yaml"),
    Path(__file__).resolve().parent.parent / "config.yaml",
]

DEFAULTS = {
    "ads_api_token": "",
    "zhipu_api_key": "",
    "zhipu_base_url": "https://open.bigmodel.cn/api/paas/v4/",
    "zhipu_model": "glm-5.1",
    "default_output_dir": "output",
}


def load_config(config_path=None):
    cfg = dict(DEFAULTS)

    if config_path:
        paths = [Path(config_path)]
    else:
        paths = _CONFIG_PATHS

    for p in paths:
        if p.is_file():
            with open(p) as f:
                file_cfg = yaml.safe_load(f) or {}
            cfg.update(file_cfg)
            break

    cfg["ads_api_token"] = cfg.get("ads_api_token") or os.environ.get("ADS_API_TOKEN", "")
    cfg["zhipu_api_key"] = cfg.get("zhipu_api_key") or os.environ.get("ZHIPU_API_KEY", "")

    return cfg
