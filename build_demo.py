"""Package only classroom source and pure Python dependencies for GitHub Pages."""
import hashlib
import re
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

# A release-specific URL keeps browsers from mixing older templates with new scripts.
digest = hashlib.sha256()
for asset in ("demo.zip", "browser.py", "worker.js", "demo.js", "static/language.js", "static/app.js", "static/style.css"):
    digest.update((root / asset).read_bytes())
version = digest.hexdigest()[:12]
index = root / "index.html"
html = index.read_text(encoding="utf8")
for asset in ("demo.js", "static/language.js", "static/style.css", "static/app.js"):
    pattern = re.escape(asset) + r"(?:[?]v=[a-f0-9]+)?"
    html = re.sub(pattern, asset + "?v=" + version, html)
index.write_text(html, encoding="utf8")
