#!/usr/bin/env python3
"""
即梦图片生成脚本 - 支持两种模式:
1. official: 火山引擎即梦官方 API（通过 volcengine Python SDK），推荐
2. free: 本地 jimeng-free-api 服务（免费但需 Cookie，每日 66 积分）
"""

import argparse
import json
import os
import sys
import time


# ============ 官方 API 模式 ============

def generate_official(prompt, output_path, req_key="jimeng_t2i_v40",
                      timeout=120, ak=None, sk=None):
    """
    调用火山引擎即梦官方 API 生成图片（异步模式）

    Args:
        prompt: 图片描述
        output_path: 输出图片路径
        req_key: 模型标识，默认 jimeng_t2i_v40（即梦 4.0）
        timeout: 超时时间（秒）
        ak: 火山引擎 AccessKey
        sk: 火山引擎 SecretKey

    Returns:
        dict: {"success": bool, "message": str, "output_path": str}
    """
    try:
        from volcengine.visual.VisualService import VisualService
    except ImportError:
        return {
            "success": False,
            "message": "volcengine SDK 未安装，请先执行: pip3 install pytz pycryptodome && 从 GitHub 克隆 volc-sdk-python 到 site-packages"
        }

    import urllib.request

    # 读取 AK/SK
    if not ak or not sk:
        ak, sk = _load_volcengine_credentials()
    if not ak or not sk:
        return {
            "success": False,
            "message": "未找到火山引擎 AK/SK，请通过 --ak/--sk 参数或环境变量 VOLCENGINE_AK/VOLCENGINE_SK 提供"
        }

    visual_service = VisualService()
    visual_service.set_ak(ak)
    visual_service.set_sk(sk)

    form = {
        "req_key": req_key,
        "prompt": prompt,
        "return_url": True
    }

    print(f"[即梦官方] 提交任务 (req_key={req_key})...")
    print(f"[即梦官方] Prompt: {prompt[:100]}{'...' if len(prompt) > 100 else ''}")

    try:
        # 提交异步任务
        resp = visual_service.cv_sync2async_submit_task(form)

        if resp.get("code") != 10000:
            return {
                "success": False,
                "message": f"提交任务失败: {json.dumps(resp, ensure_ascii=False)[:500]}"
            }

        task_id = resp.get("data", {}).get("task_id")
        if not task_id:
            return {
                "success": False,
                "message": f"未获取到 task_id: {json.dumps(resp, ensure_ascii=False)[:300]}"
            }

        print(f"[即梦官方] 任务已提交, task_id: {task_id}")

        # 轮询结果
        max_polls = timeout // 3
        for i in range(max_polls):
            time.sleep(3)
            query_form = {
                "req_key": req_key,
                "task_id": task_id,
                "req_json": json.dumps({"return_url": True})
            }
            q_resp = visual_service.cv_sync2async_get_result(query_form)
            status = q_resp.get("data", {}).get("status", "unknown")
            print(f"[即梦官方] 轮询 [{i+1}] status: {status}")

            if status == "done":
                image_urls = q_resp.get("data", {}).get("image_urls", [])
                if not image_urls:
                    # 尝试 base64
                    b64_list = q_resp.get("data", {}).get("binary_data_base64", [])
                    if b64_list:
                        import base64
                        _ensure_dir(output_path)
                        with open(output_path, "wb") as f:
                            f.write(base64.b64decode(b64_list[0]))
                        return {
                            "success": True,
                            "message": f"图片已保存至: {output_path}",
                            "output_path": output_path
                        }
                    return {
                        "success": False,
                        "message": f"任务完成但无图片数据: {json.dumps(q_resp, ensure_ascii=False)[:300]}"
                    }

                # 下载图片
                img_url = image_urls[0]
                print(f"[即梦官方] 下载图片...")
                _ensure_dir(output_path)
                urllib.request.urlretrieve(img_url, output_path)
                file_size = os.path.getsize(output_path)
                print(f"[即梦官方] 下载完成, 文件大小: {file_size / 1024:.1f} KB")
                return {
                    "success": True,
                    "message": f"图片已保存至: {output_path}",
                    "output_path": output_path
                }

            elif status in ("not_found", "expired"):
                return {
                    "success": False,
                    "message": f"任务异常: {status}, 详情: {json.dumps(q_resp, ensure_ascii=False)[:300]}"
                }

        return {
            "success": False,
            "message": f"轮询超时（{timeout}秒），任务仍在处理中"
        }

    except Exception as e:
        return {
            "success": False,
            "message": f"官方 API 调用失败: {str(e)}"
        }


# ============ Free API 模式 ============

def generate_free(prompt, output_path, api_url="http://localhost:8001",
                  ratio="1:1", resolution="2k", negative_prompt="",
                  model="jimeng-3.0", timeout=120, cookie=None):
    """
    调用本地 jimeng-free-api 服务生成图片

    Args:
        prompt: 图片描述
        output_path: 输出图片路径
        api_url: jimeng-free-api 服务地址
        ratio: 宽高比，如 "1:1", "16:9", "9:16"
        resolution: 分辨率，如 "1k", "2k", "4k"
        negative_prompt: 反向提示词
        model: 模型名称
        timeout: 超时时间（秒）
        cookie: 即梦 Cookie（None 则自动从 config.json 读取）

    Returns:
        dict: {"success": bool, "message": str, "output_path": str}
    """
    import requests

    # 检查服务
    try:
        health_resp = requests.get(f"{api_url}/health", timeout=5)
        if health_resp.status_code != 200:
            return {"success": False, "message": f"jimeng-free-api 服务异常: {health_resp.status_code}"}
    except requests.exceptions.ConnectionError:
        return {"success": False, "message": f"无法连接 jimeng-free-api ({api_url})，请先启动: cd ~/jimeng-api && npm start"}

    # 读取 Cookie
    if cookie is None:
        cookie = _load_cookie()
    if not cookie:
        return {"success": False, "message": "未找到 Cookie，请在 ~/jimeng-api/config.json 中设置"}

    # 构造请求
    payload = {"model": model, "prompt": prompt, "n": 1}
    if ratio:
        payload["ratio"] = ratio
    if resolution:
        payload["resolution"] = resolution
    if negative_prompt:
        payload["negative_prompt"] = negative_prompt

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {cookie}"
    }

    print(f"[即梦免费] 正在生成图片...")
    print(f"[即梦免费] Prompt: {prompt[:100]}{'...' if len(prompt) > 100 else ''}")

    try:
        resp = requests.post(f"{api_url}/v1/images/generations", json=payload, headers=headers, timeout=timeout)
        resp.raise_for_status()
        result = resp.json()

        if "data" not in result or not result["data"]:
            return {"success": False, "message": f"API 返回异常: {json.dumps(result, ensure_ascii=False)[:300]}"}

        image_url = result["data"][0].get("url")
        if not image_url:
            image_b64 = result["data"][0].get("b64_json")
            if image_b64:
                import base64
                _ensure_dir(output_path)
                with open(output_path, "wb") as f:
                    f.write(base64.b64decode(image_b64))
                return {"success": True, "message": f"图片已保存至: {output_path}", "output_path": output_path}
            return {"success": False, "message": "API 返回无图片 URL 或 base64"}

        # 下载
        print(f"[即梦免费] 下载图片...")
        img_resp = requests.get(image_url, timeout=30)
        img_resp.raise_for_status()
        _ensure_dir(output_path)
        with open(output_path, "wb") as f:
            f.write(img_resp.content)

        file_size = os.path.getsize(output_path)
        print(f"[即梦免费] 下载完成, 文件大小: {file_size / 1024:.1f} KB")
        return {"success": True, "message": f"图片已保存至: {output_path}", "output_path": output_path}

    except requests.exceptions.Timeout:
        return {"success": False, "message": f"请求超时（{timeout}秒）"}
    except requests.exceptions.HTTPError as e:
        return {"success": False, "message": f"API 请求失败: {e.response.status_code} {e.response.text[:300]}"}
    except Exception as e:
        return {"success": False, "message": f"生成失败: {str(e)}"}


# ============ 工具函数 ============

JIMENG_API_DIR = os.path.expanduser("~/jimeng-api")
CREDENTIALS_PATH = os.path.expanduser("~/.qclaw/volcengine-credentials.json")


def _load_cookie():
    """从 jimeng-api 的 config.json 读取 Cookie"""
    config_path = os.path.join(JIMENG_API_DIR, "config.json")
    if not os.path.exists(config_path):
        return None
    with open(config_path) as f:
        cfg = json.load(f)
    return cfg.get("cookie", "")


def _load_volcengine_credentials():
    """从凭证文件或环境变量读取火山引擎 AK/SK"""
    ak = os.environ.get("VOLCENGINE_AK", "")
    sk = os.environ.get("VOLCENGINE_SK", "")

    if ak and sk:
        return ak, sk

    if os.path.exists(CREDENTIALS_PATH):
        with open(CREDENTIALS_PATH) as f:
            creds = json.load(f)
        return creds.get("ak", ""), creds.get("sk", "")

    return "", ""


def _ensure_dir(path):
    """确保输出路径的父目录存在"""
    out_dir = os.path.dirname(path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)


# ============ 主入口 ============

def main():
    parser = argparse.ArgumentParser(description="即梦 AI 图片生成脚本")
    parser.add_argument("--prompt", required=True, help="图片描述（提示词）")
    parser.add_argument("--output", required=True, help="输出图片路径")
    parser.add_argument("--mode", default="official", choices=["official", "free"],
                        help="API 模式: official（火山引擎官方，默认）或 free（本地 jimeng-free-api）")
    parser.add_argument("--req-key", default="jimeng_t2i_v40",
                        help="官方 API 模型标识（默认 jimeng_t2i_v40 即梦 4.0）")
    parser.add_argument("--ratio", default="1:1", help="宽高比（free 模式），如 1:1, 16:9")
    parser.add_argument("--resolution", default="2k", help="分辨率（free 模式），如 1k, 2k, 4k")
    parser.add_argument("--negative-prompt", default="", help="反向提示词（free 模式）")
    parser.add_argument("--model", default="jimeng-3.0", help="模型名称（free 模式）")
    parser.add_argument("--api-url", default="http://localhost:8001", help="free API 地址")
    parser.add_argument("--timeout", type=int, default=120, help="超时时间（秒），默认 120")
    parser.add_argument("--cookie", default=None, help="即梦 Cookie（free 模式，默认从 config.json 读取）")
    parser.add_argument("--ak", default=None, help="火山引擎 AccessKey（official 模式）")
    parser.add_argument("--sk", default=None, help="火山引擎 SecretKey（official 模式）")

    args = parser.parse_args()

    if args.mode == "official":
        result = generate_official(
            prompt=args.prompt,
            output_path=args.output,
            req_key=args.req_key,
            timeout=args.timeout,
            ak=args.ak,
            sk=args.sk
        )
    else:
        result = generate_free(
            prompt=args.prompt,
            output_path=args.output,
            api_url=args.api_url,
            ratio=args.ratio,
            resolution=args.resolution,
            negative_prompt=args.negative_prompt,
            model=args.model,
            timeout=args.timeout,
            cookie=args.cookie
        )

    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result["success"] else 1)


if __name__ == "__main__":
    main()
