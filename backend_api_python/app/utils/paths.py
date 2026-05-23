"""Axi Quant 数据目录路径管理"""
import os
import platform


def get_data_dir() -> str:
    """获取数据目录路径"""
    env_dir = os.getenv("AXIQUANT_DATA_DIR")
    if env_dir:
        return env_dir

    system = platform.system()
    if system == "Darwin":
        base = os.path.expanduser("~/Library/Application Support")
    elif system == "Windows":
        base = os.getenv("APPDATA", os.path.expanduser("~"))
    else:
        base = os.path.expanduser("~/.local/share")

    return os.path.join(base, "AxiQuant")


def get_db_path() -> str:
    """获取 DuckDB 主数据库路径"""
    return os.path.join(get_data_dir(), "axiquant.duckdb")


def get_memory_db_path() -> str:
    """获取 Agent 会话记忆 SQLite 路径"""
    return os.path.join(get_data_dir(), "axiquant_memory.db")


def get_logs_dir() -> str:
    """获取日志目录"""
    return os.path.join(get_data_dir(), "logs")


def get_exports_dir() -> str:
    """获取导出文件目录"""
    return os.path.join(get_data_dir(), "exports")


def get_uploads_dir() -> str:
    """获取上传文件目录"""
    return os.path.join(get_data_dir(), "uploads")


def get_agent_memory_dir() -> str:
    """获取 Agent 持久化记忆目录"""
    return os.path.join(get_data_dir(), "agent", "memory")


def get_agent_runs_dir() -> str:
    """获取 Agent 运行目录"""
    return os.path.join(get_data_dir(), "agent", "runs")


def get_agent_skills_dir() -> str:
    """获取 Agent 用户技能目录"""
    return os.path.join(get_data_dir(), "agent", "skills", "user")


def ensure_data_dirs() -> None:
    """确保所有数据目录存在"""
    for dir_path in [get_data_dir(), get_logs_dir(), get_exports_dir(), get_uploads_dir(),
                     get_agent_memory_dir(), get_agent_runs_dir(), get_agent_skills_dir()]:
        os.makedirs(dir_path, exist_ok=True)
