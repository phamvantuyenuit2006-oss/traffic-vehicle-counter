"""
╔══════════════════════════════════════════════════╗
║   🚗  AI Traffic Vehicle Counter  🚗             ║
║   YOLOv8 + ByteTrack + OpenCV                    ║
║   Đếm xe giao thông thời gian thực               ║
╚══════════════════════════════════════════════════╝

Cách dùng:
    python counter.py --source video.mp4
    python counter.py --source 0               # webcam
    python counter.py --source video.mp4 --save
"""

import cv2
import numpy as np
import argparse
import time
from pathlib import Path
from collections import defaultdict
from ultralytics import YOLO

# ─────────────────────────────────────────────────────────────
#  CÁC LOẠI XE ĐƯỢC NHẬN DIỆN (COCO class IDs)
# ─────────────────────────────────────────────────────────────
VEHICLE_CLASSES = {
    2:  ("car",        (0, 200, 255),   "🚗 Ô tô"),
    3:  ("motorcycle", (0, 255, 128),   "🏍️  Xe máy"),
    5:  ("bus",        (255, 128, 0),   "🚌 Xe buýt"),
    7:  ("truck",      (128, 0, 255),   "🚚 Xe tải"),
    1:  ("bicycle",    (255, 200, 0),   "🚲 Xe đạp"),
}


# ─────────────────────────────────────────────────────────────
#  LỚP TRACKER CHO ĐƯỜNG ĐẾM
# ─────────────────────────────────────────────────────────────
class VehicleCounter:
    """Quản lý trạng thái đếm xe qua đường kẻ ảo."""

    def __init__(self):
        # Lưu vị trí y trước đó của mỗi xe (theo track_id)
        self.prev_positions: dict[int, float] = {}
        # Đếm số xe cho mỗi loại, theo 2 hướng
        self.counts: dict[str, dict[str, int]] = {
            cls_name: {"down": 0, "up": 0}
            for _, (cls_name, _, _) in VEHICLE_CLASSES.items()
        }
        self.total = {"down": 0, "up": 0}
        # Set các track_id đã được đếm (tránh đếm 2 lần)
        self.counted_ids: set[int] = set()

    def update(self, track_id: int, cx: float, cy: float,
               cls_id: int, line_y: int) -> str | None:
        """
        Kiểm tra xe có vượt qua đường đếm không.
        Trả về 'up' / 'down' nếu vừa đếm, None nếu chưa.
        """
        direction = None

        if track_id in self.prev_positions:
            prev_y = self.prev_positions[track_id]

            if track_id not in self.counted_ids:
                # Xe đi xuống (from top → bottom)
                if prev_y < line_y <= cy:
                    direction = "down"
                # Xe đi lên (from bottom → top)
                elif prev_y > line_y >= cy:
                    direction = "up"

                if direction and cls_id in VEHICLE_CLASSES:
                    cls_name = VEHICLE_CLASSES[cls_id][0]
                    self.counts[cls_name][direction] += 1
                    self.total[direction] += 1
                    self.counted_ids.add(track_id)

        self.prev_positions[track_id] = cy
        return direction

    def clean_lost_tracks(self, active_ids: set[int]):
        """Xóa các track đã mất khỏi bộ nhớ."""
        lost = set(self.prev_positions.keys()) - active_ids
        for tid in lost:
            self.prev_positions.pop(tid, None)
            self.counted_ids.discard(tid)


# ─────────────────────────────────────────────────────────────
#  VẼ OVERLAY THỐNG KÊ
# ─────────────────────────────────────────────────────────────
def draw_stats_panel(frame: np.ndarray, counter: VehicleCounter,
                     fps: float, frame_count: int) -> np.ndarray:
    """Vẽ bảng thống kê góc trên-trái."""
    panel_w, panel_h = 310, 260
    overlay = frame.copy()

    # Nền mờ
    cv2.rectangle(overlay, (10, 10), (10 + panel_w, 10 + panel_h),
                  (20, 20, 20), -1)
    cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

    # Viền panel
    cv2.rectangle(frame, (10, 10), (10 + panel_w, 10 + panel_h),
                  (0, 200, 255), 2)

    y = 36
    cv2.putText(frame, "TRAFFIC COUNTER AI", (20, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 200, 255), 2)
    y += 28
    total_all = counter.total["down"] + counter.total["up"]
    cv2.putText(frame, f"Tong xe: {total_all}  |  FPS: {fps:.1f}",
                (20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                (200, 200, 200), 1)
    y += 20
    cv2.line(frame, (18, y), (312, y), (60, 60, 60), 1)
    y += 14

    header = f"{'Loai xe':<14} {'Xuong':>6} {'Len':>6} {'Total':>7}"
    cv2.putText(frame, header, (20, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.42, (150, 150, 150), 1)
    y += 18

    for cls_id, (cls_name, color, label) in VEHICLE_CLASSES.items():
        d = counter.counts[cls_name]["down"]
        u = counter.counts[cls_name]["up"]
        t = d + u
        if t == 0:
            continue
        row = f"{cls_name:<14} {d:>6} {u:>6} {t:>7}"
        cv2.putText(frame, row, (20, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.44, color, 1)
        y += 18

    y += 4
    cv2.line(frame, (18, y), (312, y), (60, 60, 60), 1)
    y += 16
    cv2.putText(frame,
                f"↓ Xuong: {counter.total['down']}   "
                f"↑ Len: {counter.total['up']}",
                (20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.48,
                (255, 200, 80), 1)

    return frame


def draw_counting_line(frame: np.ndarray, line_y: int,
                       line_ratio: float) -> None:
    """Vẽ đường đếm xe với gradient màu."""
    h, w = frame.shape[:2]
    # Đường chính
    cv2.line(frame, (0, line_y), (w, line_y), (0, 255, 200), 2)
    # Nhãn
    label = f"COUNTING LINE  ({int(line_ratio * 100)}% frame)"
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.52, 1)
    cv2.rectangle(frame,
                  (w // 2 - tw // 2 - 6, line_y - th - 8),
                  (w // 2 + tw // 2 + 6, line_y + 4),
                  (0, 60, 50), -1)
    cv2.putText(frame, label,
                (w // 2 - tw // 2, line_y - 4),
                cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 255, 200), 1)


def draw_track_box(frame: np.ndarray, x1: int, y1: int, x2: int, y2: int,
                   track_id: int, cls_id: int, conf: float,
                   direction: str | None) -> None:
    """Vẽ bounding box + track ID + label cho mỗi xe."""
    if cls_id not in VEHICLE_CLASSES:
        return
    cls_name, color, _ = VEHICLE_CLASSES[cls_id]
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

    # Bounding box
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

    # Label
    label = f"#{track_id} {cls_name} {conf:.0%}"
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
    cv2.rectangle(frame, (x1, y1 - th - 8), (x1 + tw + 6, y1), color, -1)
    cv2.putText(frame, label, (x1 + 3, y1 - 4),
                cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 0, 0), 1)

    # Tâm xe
    cv2.circle(frame, (cx, cy), 4, color, -1)

    # Hiệu ứng flash khi đếm
    if direction:
        arrow = "↓" if direction == "down" else "↑"
        flash_color = (0, 255, 100) if direction == "down" else (100, 100, 255)
        cv2.rectangle(frame, (x1 - 3, y1 - 3), (x2 + 3, y2 + 3),
                      flash_color, 3)
        cv2.putText(frame, arrow, (cx - 8, cy + 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, flash_color, 2)


# ─────────────────────────────────────────────────────────────
#  HÀM CHÍNH
# ─────────────────────────────────────────────────────────────
def run(source: str, model_size: str = "n", line_ratio: float = 0.55,
        conf: float = 0.35, save: bool = False, show: bool = True):
    """
    Chạy bộ đếm xe.

    Args:
        source:     Đường dẫn video hoặc '0' cho webcam.
        model_size: Kích cỡ YOLOv8 ('n', 's', 'm', 'l', 'x').
        line_ratio: Vị trí đường đếm (0.0–1.0 theo chiều cao frame).
        conf:       Ngưỡng confidence tối thiểu (0.0–1.0).
        save:       Có lưu video kết quả không.
        show:       Có hiển thị cửa sổ không.
    """
    print(f"\n🚀  Loading YOLOv8{model_size} model...")
    model = YOLO(f"yolov8{model_size}.pt")
    print("✅  Model loaded!\n")

    # Mở nguồn video
    src = int(source) if source.isdigit() else source
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        raise RuntimeError(f"❌  Không mở được nguồn video: {source}")

    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    orig_fps = cap.get(cv2.CAP_PROP_FPS) or 30
    line_y = int(h * line_ratio)

    print(f"📹  Source  : {source}")
    print(f"📐  Kích thước: {w}×{h}  |  FPS gốc: {orig_fps:.1f}")
    print(f"📏  Đường đếm  : y = {line_y}  ({line_ratio:.0%} chiều cao)")
    print(f"🔍  Conf ngưỡng: {conf}")
    print("\n[ESC / q] để thoát\n")

    # Khởi tạo VideoWriter nếu cần lưu
    writer = None
    if save:
        out_path = Path(source).stem + "_counted.mp4" if not source.isdigit() \
            else "webcam_counted.mp4"
        writer = cv2.VideoWriter(
            out_path,
            cv2.VideoWriter_fourcc(*"mp4v"),
            orig_fps, (w, h)
        )
        print(f"💾  Đang lưu vào: {out_path}\n")

    counter = VehicleCounter()
    frame_count = 0
    fps_timer = time.time()
    display_fps = 0.0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1

        # ── Chạy YOLO tracking ──────────────────────────────
        results = model.track(
            frame,
            persist=True,          # ByteTrack: giữ ID giữa các frame
            classes=list(VEHICLE_CLASSES.keys()),
            conf=conf,
            iou=0.45,
            verbose=False,
        )

        active_ids: set[int] = set()

        if results[0].boxes is not None and results[0].boxes.id is not None:
            boxes   = results[0].boxes.xyxy.cpu().numpy().astype(int)
            ids     = results[0].boxes.id.cpu().numpy().astype(int)
            cls_ids = results[0].boxes.cls.cpu().numpy().astype(int)
            confs   = results[0].boxes.conf.cpu().numpy()

            for (x1, y1, x2, y2), tid, cid, cf in zip(boxes, ids, cls_ids, confs):
                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2
                active_ids.add(int(tid))

                direction = counter.update(int(tid), cx, cy, int(cid), line_y)
                draw_track_box(frame, x1, y1, x2, y2,
                               int(tid), int(cid), float(cf), direction)

        counter.clean_lost_tracks(active_ids)

        # ── Vẽ UI ──────────────────────────────────────────
        draw_counting_line(frame, line_y, line_ratio)

        # Tính FPS hiển thị mỗi 0.5 giây
        elapsed = time.time() - fps_timer
        if elapsed >= 0.5:
            display_fps = frame_count / elapsed if elapsed > 0 else 0
            frame_count = 0
            fps_timer = time.time()

        frame = draw_stats_panel(frame, counter, display_fps, frame_count)

        # Timestamp
        ts = time.strftime("%H:%M:%S")
        cv2.putText(frame, ts, (w - 100, h - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (120, 120, 120), 1)

        if writer:
            writer.write(frame)

        if show:
            cv2.imshow("AI Traffic Counter  |  [q] thoat", frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):  # q hoặc ESC
                break

    # ── Dọn dẹp ────────────────────────────────────────────
    cap.release()
    if writer:
        writer.release()
    cv2.destroyAllWindows()

    # In kết quả tổng hợp
    print("\n" + "═" * 48)
    print("  KẾT QUẢ ĐẾM XE")
    print("═" * 48)
    print(f"  {'Loại xe':<18} {'↓ Xuống':>10} {'↑ Lên':>10} {'Tổng':>8}")
    print("─" * 48)
    grand = 0
    for cls_id, (cls_name, _, label) in VEHICLE_CLASSES.items():
        d = counter.counts[cls_name]["down"]
        u = counter.counts[cls_name]["up"]
        t = d + u
        if t > 0:
            print(f"  {label:<22} {d:>8} {u:>10} {t:>8}")
            grand += t
    print("─" * 48)
    print(f"  {'TỔNG CỘNG':<18} "
          f"{counter.total['down']:>10} "
          f"{counter.total['up']:>10} "
          f"{grand:>8}")
    print("═" * 48 + "\n")


# ─────────────────────────────────────────────────────────────
#  CLI
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="🚗 AI Traffic Vehicle Counter — YOLOv8 + ByteTrack"
    )
    parser.add_argument("--source",     default="0",
                        help="Video file path hoặc '0' cho webcam")
    parser.add_argument("--model",      default="n",
                        choices=["n", "s", "m", "l", "x"],
                        help="Kích cỡ YOLOv8: n(ano) s(mall) m(edium) l(arge) x(large)")
    parser.add_argument("--line",       type=float, default=0.55,
                        help="Vị trí đường đếm theo chiều cao (0.0–1.0)")
    parser.add_argument("--conf",       type=float, default=0.35,
                        help="Ngưỡng confidence (0.0–1.0)")
    parser.add_argument("--save",       action="store_true",
                        help="Lưu video đầu ra")
    parser.add_argument("--no-show",    action="store_true",
                        help="Không hiển thị cửa sổ (chỉ lưu)")

    args = parser.parse_args()
    run(
        source     = args.source,
        model_size = args.model,
        line_ratio = args.line,
        conf       = args.conf,
        save       = args.save,
        show       = not args.no_show,
    )
