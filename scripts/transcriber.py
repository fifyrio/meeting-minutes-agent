"""步骤2：音视频转写（通义听悟）。

流程：ffmpeg 抽音频 → 上传 OSS 取签名 URL → 听悟离线转写（说话人分离）→
轮询 → 解析为“发言人N：……”文本，存 output/transcript.txt。
"""
import json
import subprocess
import time
import uuid

import oss2
import requests
from alibabacloud_tea_openapi import models as open_api_models
from alibabacloud_tingwu20230930 import models as tingwu_models
from alibabacloud_tingwu20230930.client import Client as TingwuClient

import config

POLL_INTERVAL = 15  # 秒
POLL_TIMEOUT = 3600


def extract_audio(video_path=config.INPUT_VIDEO, audio_path=config.AUDIO_FILE):
    if audio_path.exists():
        print(f"[audio] 已存在 {audio_path}，跳过抽取")
        return audio_path
    try:
        print(f"[audio] ffmpeg 抽取音频 {video_path} -> {audio_path}")
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(video_path), "-vn",
             "-acodec", "libmp3lame", "-ar", "16000", "-ac", "1", str(audio_path)],
            check=True, capture_output=True,
        )
        return audio_path
    except FileNotFoundError:
        print("[audio] 未安装 ffmpeg，直接上传视频原片（听悟支持视频）")
        return video_path


def upload_to_oss(audio_path):
    cfg = config.aliyun_config()
    auth = oss2.Auth(cfg["access_key_id"], cfg["access_key_secret"])
    bucket = oss2.Bucket(auth, cfg["oss_endpoint"], cfg["oss_bucket"])
    key = f"{cfg['oss_prefix']}{uuid.uuid4().hex}_{audio_path.name}"
    print(f"[oss] 上传 {audio_path} -> oss://{cfg['oss_bucket']}/{key}")
    bucket.put_object_from_file(key, str(audio_path))
    url = bucket.sign_url("GET", key, 24 * 3600)
    print("[oss] 已生成 24h 签名 URL")
    return url


def _tingwu_client():
    cfg = config.aliyun_config()
    return TingwuClient(open_api_models.Config(
        access_key_id=cfg["access_key_id"],
        access_key_secret=cfg["access_key_secret"],
        endpoint=f"tingwu.{cfg['tingwu_region']}.aliyuncs.com",
    ))


def create_task(file_url):
    cfg = config.aliyun_config()
    req = tingwu_models.CreateTaskRequest(
        type="offline",
        app_key=cfg["tingwu_app_key"],
        input=tingwu_models.CreateTaskRequestInput(
            source_language="cn",
            file_url=file_url,
            task_key=f"meeting_{uuid.uuid4().hex[:12]}",
        ),
        parameters=tingwu_models.CreateTaskRequestParameters(
            transcription=tingwu_models.CreateTaskRequestParametersTranscription(
                diarization_enabled=True,
                diarization=tingwu_models.CreateTaskRequestParametersTranscriptionDiarization(
                    speaker_count=0  # 0 = 自动识别人数
                ),
            ),
        ),
    )
    resp = _tingwu_client().create_task(req)
    task_id = resp.body.data.task_id
    print(f"[tingwu] 任务已创建 TaskId={task_id}")
    return task_id


def wait_for_result(task_id):
    client = _tingwu_client()
    deadline = time.time() + POLL_TIMEOUT
    while time.time() < deadline:
        resp = client.get_task_info(task_id)
        status = resp.body.data.task_status
        print(f"[tingwu] 状态: {status}")
        if status == "COMPLETED":
            result = resp.body.data.result
            url = result.get("Transcription") if isinstance(result, dict) \
                else getattr(result, "transcription", None)
            if not url:
                raise RuntimeError(f"任务完成但无转写结果链接: {result}")
            return url
        if status in ("FAILED", "INVALID"):
            raise RuntimeError(f"听悟任务失败: {resp.body}")
        time.sleep(POLL_INTERVAL)
    raise TimeoutError("听悟转写超时")


def parse_transcription(result_url):
    data = requests.get(result_url, timeout=60).json()
    raw_path = config.OUTPUT_DIR / "tingwu_raw.json"
    raw_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[tingwu] 原始结果已存 {raw_path}")

    paragraphs = data.get("Transcription", {}).get("Paragraphs", [])
    lines = []
    for para in paragraphs:
        speaker = para.get("SpeakerId", "?")
        text = "".join(w.get("Text", "") for w in para.get("Words", [])).strip()
        if text:
            lines.append(f"发言人{speaker}：{text}")
    if not lines:
        raise RuntimeError(f"未解析出转写内容，请检查 {raw_path} 的结构并调整 parse_transcription")
    return "\n".join(lines)


def transcribe():
    if config.TRANSCRIPT_FILE.exists():
        print(f"[transcribe] 已存在 {config.TRANSCRIPT_FILE}，跳过转写")
        return config.TRANSCRIPT_FILE.read_text(encoding="utf-8")
    audio = extract_audio()
    url = upload_to_oss(audio)
    task_id = create_task(url)
    result_url = wait_for_result(task_id)
    transcript = parse_transcription(result_url)
    config.TRANSCRIPT_FILE.write_text(transcript, encoding="utf-8")
    print(f"[transcribe] 转写文本已写入 {config.TRANSCRIPT_FILE}")
    return transcript


if __name__ == "__main__":
    transcribe()
