import os
import re
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

DATA_CSV = "data/garmin_running_activities.csv"
OUTPUT_IMG = "data/running_trend.png"

def pace_to_seconds(pace_str):
    if pd.isna(pace_str) or pace_str == "--":
        return None
    match = re.search(r"(\d+)[':](\d+)", str(pace_str))
    if match:
        return int(match.group(1)) * 60 + int(match.group(2))
    return None

def format_seconds_to_pace(seconds, _):
    if seconds is None or seconds <= 0:
        return ""
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m}'{s:02d}\""

def generate_trend_chart():
    if not os.path.exists(DATA_CSV):
        print(f">>> 数据文件不存在: {DATA_CSV}")
        return

    df = pd.read_csv(DATA_CSV)
    if df.empty or "日期" not in df.columns:
        print(">>> CSV 数据为空或缺少日期列。")
        return

    df["日期"] = pd.to_datetime(df["日期"])
    df["配速_秒"] = df["平均配速"].apply(pace_to_seconds)
    df["平均心率"] = pd.to_numeric(df["平均心率"], errors="coerce")
    
    df = df.dropna(subset=["配速_秒", "平均心率"]).sort_values("日期")
    df = df.tail(30)

    if len(df) < 2:
        print(">>> 有效跑步样本少于 2 条，暂不生成趋势图。")
        return

    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    fig, ax1 = plt.subplots(figsize=(12, 6), dpi=150)

    color_pace = "#1a73e8"
    ax1.set_xlabel("Date", fontsize=11, labelpad=10)
    ax1.set_ylabel("Pace (min/km)", color=color_pace, fontsize=11, fontweight="bold")
    line1 = ax1.plot(df["日期"], df["配速_秒"], color=color_pace, marker="o", linewidth=2, markersize=5, label="Avg Pace")
    ax1.tick_params(axis="y", labelcolor=color_pace)
    ax1.yaxis.set_major_formatter(plt.FuncFormatter(format_seconds_to_pace))
    ax1.invert_yaxis()

    ax2 = ax1.twinx()
    color_hr = "#d93025"
    ax2.set_ylabel("Heart Rate (bpm)", color=color_hr, fontsize=11, fontweight="bold")
    line2 = ax2.plot(df["日期"], df["平均心率"], color=color_hr, marker="s", linestyle="--", linewidth=1.8, markersize=5, label="Avg Heart Rate")
    ax2.tick_params(axis="y", labelcolor=color_hr)
    ax2.grid(False)

    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))
    fig.autofmt_xdate(rotation=45)

    lines = line1 + line2
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, loc="upper left", frameon=True)

    plt.title("Recent Running Trend: Pace vs. Heart Rate", fontsize=14, fontweight="bold", pad=15)
    plt.tight_layout()

    os.makedirs(os.path.dirname(OUTPUT_IMG), exist_ok=True)
    plt.savefig(OUTPUT_IMG)
    plt.close()
    print(f">>> 趋势图生成成功，已保存至: {OUTPUT_IMG}")

if __name__ == "__main__":
    generate_trend_chart()
