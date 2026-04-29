"""
demo_generate.py  –  Tạo video test giả lập xe di chuyển (không cần webcam)
Dùng khi bạn chưa có video thực để test counter.py
"""

import cv2
import numpy as np
import random
import math


# ─────────────────────────────────────────────────────────────
#  Xe giả lập
# ─────────────────────────────────────────────────────────────
class FakeCar:
    SHAPES = {
        "car":   {"color": (80, 160, 230), "w": 60, "h": 30},
        "bus":   {"color": (60, 180, 80),  "w": 90, "h": 40},
        "truck": {"color": (180, 80, 200), "w": 80, "h": 38},
        "moto":  {"color": (230, 180, 50), "w": 30, "h": 20},
    }

    def __init__(self, frame_w: int, frame_h: int):
        self.frame_w = frame_w
        self.frame_h = frame_h
        kind = random.choice(list(self.SHAPES.keys()))
        s = self.SHAPES[kind]
        self.kind  = kind
        self.color = s["color"]
        self.w     = s["w"] + random.randint(-8, 8)
        self.h     = s["h"] + random.randint(-4, 4)
        # Đi xuống hoặc lên
        self.going_down = random.random() < 0.6
        lane = random.randint(60, frame_w - 60)
        if self.going_down:
            self.x = lane
            self.y = -self.h
            self.vy = random.uniform(4, 9)
        else:
            self.x = lane
            self.y = frame_h + self.h
            self.vy = -random.uniform(4, 9)
        self.alive = True

    def update(self):
        self.y += self.vy
        if self.going_down and self.y > self.frame_h + self.h + 10:
            self.alive = False
        elif not self.going_down and self.y < -self.h - 10:
            self.alive = False

    def draw(self, frame: np.ndarray):
        x1 = int(self.x - self.w // 2)
        y1 = int(self.y - self.h // 2)
        x2 = int(self.x + self.w // 2)
        y2 = int(self.y + self.h // 2)
        # Thân xe
        cv2.rectangle(frame, (x1, y1), (x2, y2), self.color, -1)
        # Cửa sổ
        ww = int(self.w * 0.5)
        wh = int(self.h * 0.45)
        wx1 = int(self.x - ww // 2)
        wy1 = y1 + int(self.h * 0.1)
        cv2.rectangle(frame,
                      (wx1, wy1), (wx1 + ww, wy1 + wh),
                      (200, 230, 255), -1)
        # Nhãn loại xe
        cv2.putText(frame, self.kind,
                    (x1 + 2, y1 - 3),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38,
                    self.color, 1)


def generate_demo_video(output_path: str = "demo_traffic.mp4",
                        duration_sec: int = 20, fps: int = 30,
                        width: int = 640, height: int = 480):
    """Tạo video demo giao thông giả lập."""
    print(f"🎬  Tạo video demo: {output_path}")
    print(f"    {width}×{height}  |  {fps} FPS  |  {duration_sec}s\n")

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    total_frames = duration_sec * fps
    cars: list[FakeCar] = []
    spawn_counter = 0

    for frame_idx in range(total_frames):
        # Nền đường
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        frame[:] = (45, 45, 45)  # asphalt grey

        # Vạch đường
        for lx in [width // 3, 2 * width // 3]:
            for yy in range(0, height, 40):
                cv2.rectangle(frame,
                              (lx - 2, yy), (lx + 2, yy + 20),
                              (200, 200, 100), -1)

        # Sinh xe mới
        spawn_counter += 1
        if spawn_counter >= fps // 3:  # ~3 xe/giây
            if random.random() < 0.7:
                cars.append(FakeCar(width, height))
            spawn_counter = 0

        # Cập nhật & vẽ xe
        for car in cars:
            car.update()
            car.draw(frame)
        cars = [c for c in cars if c.alive]

        # Đường đếm giả lập
        ly = int(height * 0.55)
        cv2.line(frame, (0, ly), (width, ly), (0, 255, 180), 2)

        # Frame counter
        cv2.putText(frame, f"Frame {frame_idx+1}/{total_frames}",
                    (width - 180, height - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (100, 100, 100), 1)

        out.write(frame)
        if frame_idx % (fps * 2) == 0:
            print(f"  {frame_idx/total_frames*100:.0f}%...", end="\r")

    out.release()
    print(f"\n✅  Video đã tạo: {output_path}")
    print(f"    Chạy lệnh sau để đếm xe:")
    print(f"    python counter.py --source {output_path}\n")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--out",  default="demo_traffic.mp4")
    p.add_argument("--dur",  type=int, default=20, help="Thời lượng (giây)")
    p.add_argument("--fps",  type=int, default=30)
    p.add_argument("--w",    type=int, default=640)
    p.add_argument("--h",    type=int, default=480)
    a = p.parse_args()
    generate_demo_video(a.out, a.dur, a.fps, a.w, a.h)
