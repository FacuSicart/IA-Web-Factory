import json
import shutil
from pathlib import Path

from core.file_manager import save_artifact
from core.schemas import AssetsSchema


_SUBJECT_KEYWORDS: dict[str, list[str]] = {
    "logo": ["logo", "brand", "marca", "favicon", "icon"],
    "people_action": ["action", "workout", "training", "fitness", "sport", "class", "clase", "group", "grupo", "gym", "gimnasio", "entrenamiento"],
    "portrait": ["team", "equipo", "staff", "coach", "trainer", "portrait", "headshot", "persona", "profesional"],
    "environment": ["interior", "studio", "estudio", "local", "office", "oficina", "clinic", "clinica", "restaurant", "sala", "espacio", "empty", "vacio", "exterior"],
    "product": ["product", "producto", "item", "menu", "plato", "dish", "catalog", "catalogo"],
    "abstract": ["bg", "background", "fondo", "pattern", "patron", "texture", "textura", "abstract"],
}

_VECTOR_SUFFIXES = {".svg", ".ico"}

_MOOD_KEYWORDS: dict[str, list[str]] = {
    "energetic": ["gym", "fitness", "sport", "action", "workout", "energy", "power", "dinamico", "dynamic"],
    "warm": ["restaurant", "cafe", "food", "comida", "cozy", "acogedor", "warm"],
    "trustworthy": ["medical", "clinic", "health", "salud", "medico", "clinica"],
    "professional": ["office", "corporate", "business", "legal", "law", "abogado"],
}


DEFAULT_CONFIG = {
    "input_dir": "input/assets",
    "output_dir": "output/site/assets",
    "allowed_extensions": [".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".ico"],
    "image_extensions": [".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"],
    "favicon_extensions": [".ico", ".png", ".svg"],
    "max_file_size_mb": 10,
    "monitored_folders": [".", "gallery", "team"],
    "keywords": {
        "logo": ["logo", "brand", "marca"],
        "favicon": ["favicon", "icon"],
        "hero": ["hero", "principal", "cover", "portada", "banner"],
        "team": ["team", "equipo", "staff", "profesor", "profesional"],
        "gallery": ["gallery", "galeria", "foto", "image", "imagen"],
    },
}


class AssetsAgent:
    def run(self) -> dict:
        config = self._load_config()
        try:
            from core.workspace_context import get_active_workspace
            ctx = get_active_workspace()
            input_dir = ctx.assets_path
            output_dir = ctx.site_output_path / "assets"
        except Exception:
            input_dir = Path(config["input_dir"])
            output_dir = Path(config["output_dir"])
        output_dir.mkdir(parents=True, exist_ok=True)

        files = self._find_files(input_dir, config)
        copied = [self._copy_asset(path, input_dir, output_dir) for path in files]
        copied = [path for path in copied if path]

        assets = self._classify(copied, config)
        data = AssetsSchema(**assets).model_dump()
        save_artifact("assets.json", data)
        return data

    def _load_config(self) -> dict:
        path = Path("config/assets.json")
        if not path.exists():
            return DEFAULT_CONFIG
        config = json.loads(path.read_text(encoding="utf-8"))
        merged = {**DEFAULT_CONFIG, **config}
        merged["keywords"] = {**DEFAULT_CONFIG["keywords"], **config.get("keywords", {})}
        return merged

    def _find_files(self, input_dir: Path, config: dict) -> list[Path]:
        if not input_dir.exists():
            return []

        allowed = {ext.lower() for ext in config.get("allowed_extensions", [])}
        max_bytes = int(config.get("max_file_size_mb", 10) * 1024 * 1024)
        files: list[Path] = []

        for path in input_dir.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() not in allowed:
                continue
            if path.stat().st_size > max_bytes:
                print(f"  [AssetsAgent] WARNING: Asset too large, skipped: {path}")
                continue
            files.append(path)

        return sorted(files, key=lambda p: str(p).lower())

    def _copy_asset(self, path: Path, input_dir: Path, output_dir: Path) -> str:
        relative = path.relative_to(input_dir)
        destination = output_dir / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)
        return str(Path("assets") / relative).replace("\\", "/")

    def _infer_asset_metadata(self, path: str, category: str) -> dict:
        """Infer asset metadata from filename and category without CV or AI."""
        lower = path.lower()
        suffix = Path(lower).suffix
        style = "vector" if suffix in _VECTOR_SUFFIXES else "photography"

        if category in ("logo", "favicon"):
            subject = "logo"
            confidence = 0.95
        elif category == "team":
            subject = "portrait"
            confidence = 0.85
        else:
            subject = "generic"
            confidence = 0.50
            for subj, keywords in _SUBJECT_KEYWORDS.items():
                if any(kw in lower for kw in keywords):
                    subject = subj
                    confidence = 0.75
                    break

        mood = None
        for m, keywords in _MOOD_KEYWORDS.items():
            if any(kw in lower for kw in keywords):
                mood = m
                confidence = min(confidence + 0.05, 0.95)
                break

        return {
            "source": "filename_inference",
            "subject": subject,
            "style": style,
            "mood": mood,
            "confidence": round(confidence, 2),
        }

    def _classify(self, files: list[str], config: dict) -> dict:
        keywords = config.get("keywords", {})
        image_extensions = {ext.lower() for ext in config.get("image_extensions", [])}
        favicon_extensions = {ext.lower() for ext in config.get("favicon_extensions", [])}

        result: dict = {
            "logo": "",
            "favicon": "",
            "hero": "",
            "gallery": [],
            "team": [],
            "other": [],
            "all": files,
            "logo_metadata": None,
            "favicon_metadata": None,
            "hero_metadata": None,
            "gallery_metadata": [],
            "team_metadata": [],
        }

        for file in files:
            lower = file.lower()
            suffix = Path(lower).suffix
            parts = set(Path(lower).parts)

            if not result["favicon"] and suffix in favicon_extensions and self._matches(lower, keywords["favicon"]):
                result["favicon"] = file
                result["favicon_metadata"] = self._infer_asset_metadata(file, "favicon")
                continue

            if not result["logo"] and suffix in image_extensions and self._matches(lower, keywords["logo"]):
                result["logo"] = file
                result["logo_metadata"] = self._infer_asset_metadata(file, "logo")
                continue

            if not result["hero"] and suffix in image_extensions and self._matches(lower, keywords["hero"]):
                result["hero"] = file
                result["hero_metadata"] = self._infer_asset_metadata(file, "hero")
                continue

            if suffix in image_extensions and ("team" in parts or self._matches(lower, keywords["team"])):
                result["team"].append(file)
                result["team_metadata"].append(self._infer_asset_metadata(file, "team"))
                continue

            if suffix in image_extensions and ("gallery" in parts or self._matches(lower, keywords["gallery"])):
                result["gallery"].append(file)
                result["gallery_metadata"].append(self._infer_asset_metadata(file, "gallery"))
                continue

            if suffix in image_extensions and not result["hero"]:
                result["hero"] = file
                result["hero_metadata"] = self._infer_asset_metadata(file, "hero")
                continue

            result["other"].append(file)

        if not result["favicon"]:
            for file in files:
                if Path(file.lower()).suffix == ".ico":
                    result["favicon"] = file
                    result["favicon_metadata"] = self._infer_asset_metadata(file, "favicon")
                    break

        return result

    def _matches(self, text: str, keywords: list[str]) -> bool:
        return any(keyword.lower() in text for keyword in keywords)
