import sys
from pathlib import Path
import tempfile
import traceback
import ctypes
import runpy

def startup_log():
    # The data folder may be the cause of the failure, so the temporary folder is the fallback.
    try:
        from configuracao import DATA
        file=DATA/"logs/inicializacao.log"
        file.parent.mkdir(parents=True,exist_ok=True)
        return file
    except Exception:
        return Path(tempfile.gettempdir())/"HydraTrainStudio-inicializacao.log"

if __name__=="__main__":
    try:
        import configuracao  # noqa: F401  Creates the data folder before the window opens.
        if sys.platform=="win32":
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("HydraTrainStudio.Desktop")
        from studio_shell import log
        log.info("Início HydraTrainStudio")
        runpy.run_path(str(Path(__file__).with_name("hydra.py")),run_name="__main__")
    except Exception as exc:
        file=startup_log()
        try:file.write_text(traceback.format_exc(),encoding="utf-8")
        except OSError:pass
        if sys.platform!="win32":raise
        hint="\nVerifique se a pasta de instalação permite gravação." if isinstance(exc,PermissionError) else ""
        ctypes.windll.user32.MessageBoxW(None,f"{exc}{hint}\nRegistro: {file}","HydraTrainStudio",16)
