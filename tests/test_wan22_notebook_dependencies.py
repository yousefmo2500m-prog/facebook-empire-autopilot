import ast
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CELLS_PATH = ROOT / "kaggle" / "wan22_cells.py"


def load_cells_module():
    spec = importlib.util.spec_from_file_location("wan22_cells_test", CELLS_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_kaggle_install_cell_installs_and_checks_ftfy_before_diffusers():
    cells = load_cells_module()
    install = cells.INSTALL_CELL

    # Ensure ftfy is a declared, direct notebook dependency and gets imported
    # during setup, before diffusers is loaded and inference can start.
    tree = ast.parse(install)
    source = install
    assert '"ftfy"' in source
    imports = [node for node in ast.walk(tree) if isinstance(node, ast.Import)]
    imported_names = {alias.name for node in imports for alias in node.names}
    assert "ftfy" in imported_names
    assert "diffusers" in imported_names
    assert source.index("import diffusers") > source.index('"ftfy"')


def test_built_notebook_includes_ftfy_setup_and_cells_compile():
    import sys
    sys.path.insert(0, str(ROOT))
    try:
        import wan22_kaggle
        notebook = json.loads(wan22_kaggle.build_notebook({
            "model_id": "test/model", "prompt": "test", "negative_prompt": "",
            "width": 704, "height": 1280, "frames_fallbacks": [17], "steps": 2,
            "guidance_scale": 1.0, "out_path": "/tmp/out.mp4",
            "image_path": "/tmp/in.jpg", "image_b64": "",
        }))
    finally:
        sys.path.remove(str(ROOT))

    sources = ["".join(cell["source"]) for cell in notebook["cells"]]
    assert '"ftfy"' in sources[2]
    assert "import diffusers, torch, ftfy" in sources[2]
    for index, source in enumerate(sources):
        compile(source, f"wan22-notebook-cell-{index}", "exec")
