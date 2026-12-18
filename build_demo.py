"""Package only classroom source and pure Python dependencies for GitHub Pages."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from importlib.util import find_spec

root = Path(__file__).parent
with ZipFile(root / "demo.zip", "w", ZIP_DEFLATED) as bundle:
    for pattern in ("app.py", "accounts.py", "notifications.py", "admin.py", "guide.py", "templates/*.html", "database/*.sql", "database/demo.py"):
        for path in root.glob(pattern):
            bundle.write(path, path.relative_to(root))
    for module in ("flask", "werkzeug", "jinja2", "markupsafe", "click", "itsdangerous", "blinker"):
        directory = Path(find_spec(module).origin).parent
        for path in directory.rglob("*.py"):
            bundle.write(path, path.relative_to(directory.parent))
        for metadata in directory.parent.glob(module + "-*.dist-info/METADATA"):
            bundle.write(metadata, metadata.relative_to(directory.parent))
        for license_file in directory.parent.glob(module + "-*.dist-info/**/LICENSE*"):
            bundle.write(license_file, "licenses/" + module + "/" + license_file.name)
