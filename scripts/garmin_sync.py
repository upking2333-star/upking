import os
from datetime import timedelta
from garminconnect import Garmin, GarminConnectAuthenticationError
import pandas as pd

IS_CN = os.getenv("GARMIN_IS_CN", "true").lower() == "true"
GARMIN_EMAIL = os.getenv("GARMIN_EMAIL")
GARMIN_PASSWORD = os.getenv("GARMIN_PASSWORD")

DATA_DIR = "data"
OUTPUT_CSV = os.path.join(DATA_DIR, "garmin_running_activities.csv")

def init_garmin_client():
    if not GARMIN_EMAIL or not GARMIN_PASSWORD:
        raise ValueError("缺少环境变量: GARMIN_EMAIL 或 GARMIN_PASSWORD")
    
    print(f">>> 正在连接 Garmin Connect (国区: {IS_CN})...")
    # 新版 garminconnect 要求在初始化时传入邮箱和密码，login() 留空
    garmin = Garmin(GARMIN_EMAIL, GARMIN_PASSWORD, is_cn=IS_CN)
    try:
        garmin.login()
        print(">>> 登录成功！")
        return garmin
    except GarminConnectAuthenticationError as e:
        print(f">>> 认证失败，请检查账号密码: {e}")
        return None
    except Exception as e:
        print(f">>> 登录出现异常: {e}")
        return None

def format_pace(speed_mps):
    if not speed_mps or speed_mps <= 0:
        return "--"
    sec_per_km = 1000.0 / speed_mps
    return f"{int(sec_per_km // 60)}'{int(sec_per_km % 60):02d}\""

def sync_activities(garmin, fetch_limit=30):
    os.makedirs(DATA_DIR, exist_ok=True)
    print(f">>> 正在拉取最近 {fetch_limit} 条活动...")
    activities = garmin.get_activities(0, fetch_limit)
    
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
    client = init_garmin_client()
    if client:
        sync_activities(client, fetch_limit=20)
