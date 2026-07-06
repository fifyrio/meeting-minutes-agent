"""统一配置：所有密钥/参数从项目根目录 .env 读取，严禁硬编码。"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _get(key: str, default: str | None = None, required: bool = False) -> str | None:
    val = os.getenv(key, default)
    if required and not val:
        sys.exit(f"[config] 缺少必需环境变量 {key}，请在 {PROJECT_ROOT / '.env'} 中配置")
    return val


# --- 路径（相对项目根目录） ---
INPUT_VIDEO = PROJECT_ROOT / _get("INPUT_VIDEO", "input/1.mp4")
TEMPLATE_DOCX = PROJECT_ROOT / _get("TEMPLATE_DOCX", "samples/template.docx")
OUTPUT_DIR = PROJECT_ROOT / _get("OUTPUT_DIR", "output")
OUTPUT_DIR.mkdir(exist_ok=True)

TEMPLATE_SPEC = OUTPUT_DIR / "template_spec.json"
AUDIO_FILE = OUTPUT_DIR / "audio.mp3"
TRANSCRIPT_FILE = OUTPUT_DIR / "transcript.txt"
SUMMARY_FILE = OUTPUT_DIR / "summary.json"
FINAL_DOCX = OUTPUT_DIR / "会议纪要.docx"


# --- DeepSeek ---
def deepseek_config():
    return {
        "api_key": _get("DEEPSEEK_API_KEY", required=True),
        "base_url": _get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        "model": _get("DEEPSEEK_MODEL", "deepseek-chat"),
    }


# --- 阿里云（听悟 + OSS） ---
def aliyun_config():
    return {
        "access_key_id": _get("ALIBABA_CLOUD_ACCESS_KEY_ID", required=True),
        "access_key_secret": _get("ALIBABA_CLOUD_ACCESS_KEY_SECRET", required=True),
        "tingwu_app_key": _get("TINGWU_APP_KEY", required=True),
        "tingwu_region": _get("TINGWU_REGION", "cn-beijing"),
        "oss_endpoint": _get("OSS_ENDPOINT", required=True),
        "oss_bucket": _get("OSS_BUCKET_NAME", required=True),
        "oss_prefix": _get("OSS_UPLOAD_PREFIX", "meeting-audio/"),
    }
