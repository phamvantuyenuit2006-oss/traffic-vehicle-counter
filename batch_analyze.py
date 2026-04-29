"""
batch_analyze.py  –  Phân tích nhiều video cùng lúc, xuất báo cáo CSV/JSON
"""

import argparse
import csv
import json
import time
from pathlib import Path
from ultralytics import YOLO
from counter import VehicleCounter, VEHICLE_CLASSES


def analyze_video(video_path: str, model: YOLO,
                  line_ratio: float = 0.55,
                  conf: float = 0.35) -> dict:
    """Phân tích 1 video, trả về dict kết quả."""
    import cv2

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return {"file": video_path, "error": "Không mở được file"}

    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    line_y = int(h * line_ratio)
    duration_sec = total_frames / fps

    counter = VehicleCounter()
    processed = 0
    t_start = time.time()

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        results = model.track(
            frame, persist=True,
            classes=list(VEHICLE_CLASSES.keys()),
            conf=conf, iou=0.45, verbose=False,
        )

        active_ids = set()
        if results[0].boxes is not None and results[0].boxes.id is not None:
            boxes   = results[0].boxes.xyxy.cpu().numpy().astype(int)
            ids     = results[0].boxes.id.cpu().numpy().astype(int)
            cls_ids = results[0].boxes.cls.cpu().numpy().astype(int)
            for (x1,y1,x2,y2), tid, cid in zip(boxes, ids, cls_ids):
                cx, cy = (x1+x2)//2, (y1+y2)//2
                active_ids.add(int(tid))
                counter.update(int(tid), cx, cy, int(cid), line_y)
        counter.clean_lost_tracks(active_ids)

        processed += 1
        if processed % 100 == 0:
            pct = processed / total_frames * 100 if total_frames > 0 else 0
            print(f"  [{Path(video_path).name}] {pct:.0f}%  "
                  f"({processed}/{total_frames})", end="\r")

    cap.release()
    elapsed = time.time() - t_start
    grand_total = sum(
        counter.counts[n]["down"] + counter.counts[n]["up"]
        for _, (n, _, _) in VEHICLE_CLASSES.items()
    )

    result = {
        "file":          Path(video_path).name,
        "duration_sec":  round(duration_sec, 1),
        "total_vehicles": grand_total,
        "direction_down": counter.total["down"],
        "direction_up":   counter.total["up"],
        "process_time_sec": round(elapsed, 1),
        "vehicles_per_min": round(grand_total / (duration_sec / 60), 1)
                             if duration_sec > 0 else 0,
    }
    for cls_id, (cls_name, _, _) in VEHICLE_CLASSES.items():
        d = counter.counts[cls_name]["down"]
        u = counter.counts[cls_name]["up"]
        result[f"{cls_name}_down"] = d
        result[f"{cls_name}_up"]   = u
        result[f"{cls_name}_total"] = d + u

    print(f"  [{Path(video_path).name}] ✅  Tổng: {grand_total} xe "
          f"trong {duration_sec:.0f}s  ({elapsed:.1f}s xử lý)")
    return result


def main():
    parser = argparse.ArgumentParser(
        description="Batch analyze nhiều video traffic"
    )
    parser.add_argument("videos", nargs="+",
                        help="Danh sách file video")
    parser.add_argument("--model", default="n",
                        choices=["n","s","m","l","x"])
    parser.add_argument("--line",  type=float, default=0.55)
    parser.add_argument("--conf",  type=float, default=0.35)
    parser.add_argument("--out",   default="traffic_report",
                        help="Tên file đầu ra (không cần đuôi)")
    args = parser.parse_args()

    print(f"\n🚀  Loading YOLOv8{args.model}...")
    model = YOLO(f"yolov8{args.model}.pt")
    print(f"✅  Sẵn sàng phân tích {len(args.videos)} video\n")

    all_results = []
    for v in args.videos:
        if not Path(v).exists():
            print(f"⚠️   Bỏ qua (không tìm thấy): {v}")
            continue
        all_results.append(
            analyze_video(v, model, args.line, args.conf)
        )

    if not all_results:
        print("Không có kết quả nào.")
        return

    # ── Xuất CSV ─────────────────────────────────────────────
    csv_path = args.out + ".csv"
    keys = list(all_results[0].keys())
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(all_results)

    # ── Xuất JSON ────────────────────────────────────────────
    json_path = args.out + ".json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)

    print(f"\n📊  Báo cáo đã lưu:")
    print(f"    CSV  → {csv_path}")
    print(f"    JSON → {json_path}")

    # Tóm tắt nhanh
    total_all = sum(r.get("total_vehicles", 0) for r in all_results)
    print(f"\n📌  Tổng tất cả video: {total_all} xe\n")


if __name__ == "__main__":
    main()
