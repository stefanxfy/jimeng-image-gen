#!/usr/bin/env python3
"""
即梦 Cookie 一键更新脚本

用法:
  # 交互式（会提示输入新 Cookie）
  python3 update-cookie.py
  
  # 直接传入新 Cookie
  python3 update-cookie.py --cookie "完整Cookie字符串"
  
  # 从文件读取（比如从浏览器导出的文件）
  python3 update-cookie.py --file /path/to/cookie.txt
"""

import argparse
import json
import os
import sys
from datetime import datetime

JIMENG_API_DIR = os.path.expanduser("~/jimeng-api")
CONFIG_PATH = os.path.join(JIMENG_API_DIR, "config.json")


def load_current_config():
    """加载当前配置"""
    if not os.path.exists(CONFIG_PATH):
        return {}
    with open(CONFIG_PATH) as f:
        return json.load(f)


def validate_cookie(cookie: str) -> tuple[bool, str]:
    """
    验证 Cookie 是否是有效的即梦完整 Cookie
    
    Returns: (是否有效, 提示信息)
    """
    if not cookie or not cookie.strip():
        return False, "Cookie 为空"
    
    cookie = cookie.strip()
    
    # 检查是否包含关键字段（至少有分号，说明是多字段完整 Cookie）
    if "; " not in cookie:
        return False, (
            "❌ 这不是完整的 Cookie 字符串。\n"
            "   完整 Cookie 应包含多个 key=value 对（用分号+空格分隔），\n"
            "   如: _tea_web_id=xxx; x-web-secsdk-uid=xxx; ...\n\n"
            "   请确认你复制的是浏览器 Request Headers 里 Cookie 那一行的**完整值**。"
        )
    
    # 提取所有字段名
    keys = [k.split("=")[0].strip() for k in cookie.split("; ") if "=" in k]
    
    # 检查关键字段是否存在
    required_keys = ["sid_guard", "_tea_web_id"]
    missing = [k for k in required_keys if k not in keys]
    
    if missing:
        return False, (
            f"⚠️ Cookie 缺少关键字段: {', '.join(missing)}\n"
            f"   当前包含 {len(keys)} 个字段: {keys[:8]}...\n\n"
            f"   这可能不是即梦的完整 Cookie，请重新复制。"
        )
    
    return True, f"✅ Cookie 验证通过，包含 {len(keys)} 个字段"


def update_cookie(new_cookie: str) -> dict:
    """
    更新 config.json 中的 cookie 字段
    
    Returns: {"success": bool, "message": str}
    """
    new_cookie = new_cookie.strip()
    
    # 去掉可能带的前缀 "Cookie: " 或类似
    if new_cookie.lower().startswith("cookie:"):
        new_cookie = new_cookie[len("Cookie:"):].strip()
    
    # 验证
    valid, msg = validate_cookie(new_cookie)
    if not valid:
        return {"success": False, "message": msg}
    
    # 加载当前配置
    cfg = load_current_config()
    
    # 备份旧 Cookie
    old_cookie = cfg.get("cookie", "")
    if old_cookie:
        backup_path = os.path.join(JIMENG_API_DIR, "config.json.backup")
        try:
            with open(backup_path, "w") as f:
                json.dump({"cookie": old_cookie, "updated_at": cfg.get("updated_at", "unknown")}, f, ensure_ascii=False)
        except Exception:
            pass
    
    # 更新
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cfg["cookie"] = new_cookie
    cfg["updated_at"] = now
    
    try:
        with open(CONFIG_PATH, "w") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        
        keys = [k.split("=")[0] for k in new_cookie.split("; ") if "=" in k]
        return {
            "success": True,
            "message": (
                f"✅ Cookie 更新成功！\n"
                f"   字段数: {len(keys)}\n"
                f"   更新时间: {now}\n"
                f"   配置文件: {CONFIG_PATH}\n"
                f"   旧 Cookie 已备份至 config.json.backup"
            )
        }
    except Exception as e:
        return {"success": False, "message": f"写入失败: {e}"}


def main():
    parser = argparse.ArgumentParser(description="即梦 Cookie 一键更新工具")
    parser.add_argument("--cookie", default=None, help="直接传入新 Cookie")
    parser.add_argument("--file", default=None, help="从文件读取 Cookie")
    parser.add_argument("--show", action="store_true", help="显示当前 Cookie 状态")
    parser.add_argument("--verify", action="store_true", help="验证当前 Cookie 是否有效（发测试请求）")

    args = parser.parse_args()

    # 显示状态
    if args.show:
        cfg = load_current_config()
        cookie = cfg.get("cookie", "")
        if not cookie:
            print("⚠️ 当前未配置 Cookie")
            print(f"   配置文件: {CONFIG_PATH}")
            sys.exit(1)
        
        print(f"📋 当前 Cookie 状态:")
        print(f"   长度: {len(cookie)} 字符")
        print(f"   更新时间: {cfg.get('updated_at', '未知')}")
        
        if "; " in cookie:
            keys = [k.split("=")[0] for k in cookie.split("; ") if "=" in k]
            print(f"   字段数: {len(keys)}")
            print(f"   关键字段: sid_guard={'✅' if 'sid_guard' in keys else '❌'}, "
                  f"_tea_web_id={'✅' if '_tea_web_id' in keys else '❌'}")
            
            # 显示 sid_guard 的过期信息（如果可解析）
            for field in cookie.split("; "):
                if field.startswith("sid_guard="):
                    val = field.split("=", 1)[1]
                    print(f"   sid_guard 前80字符: {val[:80]}...")
        else:
            print(f"   ⚠️ 格式异常：不含分号分隔符")
        
        sys.exit(0)

    # 验证 Cookie（发实际请求）
    if args.verify:
        import requests
        cfg = load_current_config()
        cookie = cfg.get("cookie", "")
        if not cookie:
            print("❌ 未配置 Cookie，无法验证")
            sys.exit(1)
        
        print("🔍 正在验证 Cookie（发送测试请求）...")
        try:
            resp = requests.post(
                "http://localhost:8001/v1/images/generations",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {cookie}"
                },
                json={"model": "jimeng-3.0", "prompt": "test verify", "n": 1},
                timeout=30
            )
            result = resp.json()
            if "data" in result and result["data"]:
                print("✅ Cookie 有效！API 调用成功")
            elif "detail" in result and result["detail"] == "Unauthorized":
                print("❌ Cookie 已失效或被拒绝")
                print("   请运行: python3 update-cookie.py")
            else:
                print(f"⚠️ 返回异常: {json.dumps(result, ensure_ascii=False)[:200]}")
        except requests.exceptions.ConnectionError:
            print("⚠️ jimeng-free-api 服务未启动 (localhost:8001)")
            print("   请先启动: cd ~/jimeng-api && npm start")
        except Exception as e:
            print(f"❌ 验证失败: {e}")
        sys.exit(0)

    # 确定 Cookie 来源
    new_cookie = None
    
    if args.cookie:
        new_cookie = args.cookie
    elif args.file:
        if not os.path.exists(args.file):
            print(f"❌ 文件不存在: {args.file}")
            sys.exit(1)
        with open(args.file) as f:
            new_cookie = f.read().strip()
    else:
        # 交互式
        print("=" * 50)
        print("🍪 即梦 Cookie 更新工具")
        print("=" * 50)
        print()
        print("获取步骤:")
        print("  1. 打开 https://jimeng.jianying.com 并登录")
        print("  2. 按 F12 → Network 标签")
        print("  3. 随便生成一张图（或刷新页面）")
        print("  4. 点任意 jimeng.jianying.com 的请求")
        print("  5. 找 Request Headers → Cookie 那一行")
        print("  6. 复制整行值（_tea_web_id=... 全部）")
        print()
        print("-" * 50)
        
        new_cookie = input("粘贴 Cookie: ").strip()
        
        # 也支持从剪贴板的多行输入中提取
        # 有些浏览器复制出来的格式是 "Cookie: xxx"
        lines = new_cookie.strip().split("\n")
        if len(lines) > 1:
            # 多行输入，找包含 _tea_web_id 的那行
            for line in lines:
                if "_tea_web_id" in line or "sid_guard" in line:
                    # 去掉可能的 "Cookie:" 前缀
                    if ":" in line:
                        line = line.split(":", 1)[1].strip()
                    new_cookie = line
                    break
        
        if not new_cookie or new_cookie.lower() == "q" or len(new_cookie) < 20:
            print("已取消")
            sys.exit(0)

    # 执行更新
    result = update_cookie(new_cookie)
    print(result["message"])
    sys.exit(0 if result["success"] else 1)


if __name__ == "__main__":
    main()
