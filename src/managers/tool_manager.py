import os
import sys
import tempfile
import threading
import atexit
from typing import Optional
import win32api
import win32con

class ToolManager():
    _lock_instance = threading.Lock()
    _instance = None

    def __init__(self, dll_name: str = "pptx_compressor.dll"):
        if ToolManager._instance is not None:
            raise RuntimeError('Use ToolManager.instance() instead of direct init!')

        self._dll_name = dll_name
        self._cache = {}
        self._lock = threading.Lock()

        atexit.register(self._cleanup)

    @classmethod
    def instance(cls, dll_name: str = "pptx_compressor.dll"):
        with cls._lock_instance:
            if cls._instance is None:
                cls._instance = ToolManager(dll_name)
            return cls._instance

    def _get_dll_path(self):
        # Prod (frozen with cx_freeze)
        if getattr(sys, "frozen", False):
            exe_dir = os.path.dirname(sys.executable)
            return os.path.join(exe_dir, self._dll_name)
        else: # Dev (within the 'shared' folder in the root project directory)
            exe_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
            return os.path.join(exe_dir, "shared", self._dll_name)

    @staticmethod
    def is_dll_available(dll_name: str = "pptx_compressor.dll") -> bool:
        """Check if the DLL file exists at the expected location."""
        if getattr(sys, "frozen", False):
            path = os.path.join(os.path.dirname(sys.executable), dll_name)
        else:
            path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "shared", dll_name)
        return os.path.isfile(path)

    def _extract_resource(self, h_module: int, resource_id: str, suffix: str):
        data = win32api.LoadResource(h_module, win32con.RT_RCDATA, resource_id)
        with tempfile.NamedTemporaryFile('wb', suffix=suffix, delete=False) as temp:
            temp.write(data)
            temp.flush()
            return temp.name

    def load_tool(self, tool_name: str, config_file: Optional[str] = None):
        # Normalize tool_name and config_file
        tool_name = (
            tool_name + ".exe" if not tool_name.endswith(".exe") else tool_name
        ).lower()
        config_file = config_file.lower() if config_file else None

        with self._lock:
            if (tool_name, config_file) in self._cache:
                return self._cache[(tool_name, config_file)]

            h_module = None

            try:
                dll_path = self._get_dll_path()
                h_module = win32api.LoadLibraryEx(dll_path, 0, win32con.LOAD_LIBRARY_AS_DATAFILE | win32con.DONT_RESOLVE_DLL_REFERENCES)

                # List all rcdata resources
                rcdata_ids = win32api.EnumResourceNames(h_module, win32con.RT_RCDATA)
                resource_ids = {}

                for name in rcdata_ids:
                    resource_ids[str(name).replace("\"", "").lower()] = name

                if tool_name not in resource_ids:
                    raise FileNotFoundError(f"Tool {tool_name} not found in DLL!")

                tool_path = self._extract_resource(h_module, resource_ids[tool_name], os.path.splitext(tool_name)[1])
                config_path = None

                if config_file:
                    if config_file not in resource_ids:
                        raise FileNotFoundError(f"Config {config_file} not found in DLL!")

                    config_path = self._extract_resource(h_module, resource_ids[config_file], os.path.splitext(config_file)[1])

                result = {
                    "tool": tool_path,
                    "config": config_path,
                    "error": None
                }
                self._cache[(tool_name, config_file)] = result

                return result
            except Exception as e:
                return {
                    "tool": None,
                    "config": None,
                    "error": str(e)
                }
            finally:
                if h_module:
                    win32api.FreeLibrary(h_module)

    def _cleanup(self):
        with self._lock:
            for entry in self._cache.values():
                for tmp in (entry['tool'], entry['config']):
                    if os.path.exists(tmp):
                        try: os.remove(tmp)
                        except Exception: pass

            self._cache.clear()