import os
import json
import base64
from datetime import timedelta
import garth
import pandas as pd

IS_CN = os.getenv("GARMIN_IS_CN", "true").lower() == "true"
GARMIN_TOKENS = os.getenv("GARMIN_TOKENS")

DATA_DIR = "data"
TOKEN_DIR = "/tmp/garmin_tokens"
OUTPUT_CSV = os.path.join(DATA_DIR, "garmin_running_activities.csv")

def init_garth():
    if not GARMIN_TOKENS:
        raise ValueError("缺少环境变量: GARMIN_TOKENS")

    garth.configure(domain="garmin.cn" if IS_CN else "garmin.com")
    os.makedirs(TOKEN_DIR, exist_ok=True)
    files = json.loads(base64.b64decode(GARMIN_TOKENS).decode())
    for filename, content in files.items():
        with open(os.path.join(TOKEN_DIR, filename), "w", encoding="utf-8") as f:
            f.write(content)

    garth.resume(TOKEN_DIR)
    print(f">>> Token 加载成功！(目标区服: {'garmin.cn' if IS_CN else 'garmin.com'})")

def format_pace(speed_mps):
    if not speed_mps or speed_mps <= 0:
        return "--"
    sec_per_km = 1000.0 / speed_mps
    return f"{int(sec_per_km // 60)}'{int(sec_per_km % 60):02d}\""

def sync_activities(fetch_limit=30):
    os.makedirs(DATA_DIR, exist_ok=True)
    print(f">>> 正在拉取最近 {fetch_limit} 条活动...")
    activities = garth.connectapi(
        "/activitylist-service/activities/search/activities",
        params={"start": 0, "limit": fetch_limit}
    )

    new_records = []
    for act in activities:
        activity_type = act.get("activityType", {}).get("typeKey", "")
        if "running" not in activity_type.lower():
            continue

        new_records.append({
            "活动ID": act.get("activityId"),
            "日期": act.get("startTimeLocal", "")[:10],
            "时间": act.get("startTimeLocal", "")[11:16],
            "活动名称": act.get("activityName", "跑步"),
            "类型": activity_type,
            "距离(km)": round(act.get("distance", 0) / 1000.0, 2),
            "用时": str(timedelta(seconds=int(act.get("duration", 0)))),
            "平均配速": format_pace(act.get("averageSpeed", 0)),
            "平均心率": act.get("averageHR", "--"),
            "最大心率": act.get("maxHR", "--"),
            "平均步频(spm)": int(act.get("averageRunningCadenceInStepsPerMinute") or 0),
            "累计爬升(m)": act.get("elevationGain", 0),
            "有氧TE": act.get("aerobicTrainingEffect", "--"),
            "无氧TE": act.get("anaerobicTrainingEffect", "--"),
            "活动负荷": act.get("activityTrainingLoad", "--"),
        })

    if not new_records:
        print(">>> 未拉取到跑步记录。")
        return

    new_df = pd.DataFrame(new_records)

    if os.path.exists(OUTPUT_CSV):
        old_df = pd.read_csv(OUTPUT_CSV)
        combined_df = pd.concat([new_df, old_df], ignore_index=True)
        combined_df.drop_duplicates(subset=["活动ID"], keep="first", inplace=True)
    else:
        combined_df = new_df

    combined_df.sort_values(by="活动ID", ascending=False, inplace=True)
    combined_df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
    print(f">>> 数据合并完成，当前总计有效跑步记录: {len(combined_df)} 条。")

if __name__ == "__main__":
    init_garth()
    sync_activities(fetch_limit=20)
