# Contributing to OpenMediaStudio

We welcome pull requests for new Spatial 3D templates, LLM/TTS adapters, QA checks, and official platform plugins!

## 1. Adding a New TTS Backend (30 lines)
Implement `TTSBackend` in `src/oms/audio/tts_backends.py`:
- `provider_name: str`
- `is_available() -> bool`
- `synthesize_sentence(text: str, output_wav: Path) -> float`

## 2. Building an External Publishing Plugin
Create a folder `<your-plugin>/plugin.py` inside `_runtime/plugins/` (or point `OMS_PLUGIN_DIRS` to it):

```python
from oms.publisher.adapters import PlatformAdapter, PublishPackage

class MyPlatformAdapter(PlatformAdapter):
    platform = "my_platform"
    display_name = "My Platform Plugin"
    supports_live_upload = True

    def execute_delivery(self, package: PublishPackage, *, mode: str) -> dict:
        return {"executed": True, "status": "UPLOADED", "remote_object_id": "123"}

def register_adapters(settings):
    return [MyPlatformAdapter()]
```

## 3. Code Quality Checks
```bash
pytest -v
ruff check src tests
```
