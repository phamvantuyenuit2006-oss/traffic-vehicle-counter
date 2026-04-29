# 🚗 AI Traffic Vehicle Counter

Hệ thống đếm xe giao thông tự động sử dụng **YOLOv8** (nhận diện) + **ByteTrack** (tracking) + **OpenCV** (xử lý video).

---

## 📋 Tính năng

| Tính năng | Mô tả |
|---|---|
| 🎯 Nhận diện | YOLOv8 pre-trained COCO — 5 loại xe |
| 🔄 Tracking | ByteTrack — giữ ID xe qua các frame |
| 📏 Đường đếm | Đường kẻ ảo, đếm 2 chiều ↑↓ |
| 📊 Thống kê | Real-time panel + xuất CSV/JSON |
| 🎬 Đầu vào | Video file, webcam, hoặc stream URL |
| 💾 Lưu kết quả | Video output + báo cáo |

### Loại xe được nhận diện
- 🚗 Ô tô (car)
- 🏍️ Xe máy (motorcycle)  
- 🚌 Xe buýt (bus)
- 🚚 Xe tải (truck)
- 🚲 Xe đạp (bicycle)

---

## 🛠️ Cài đặt

```bash
# 1. Clone / tải project
cd traffic_counter

# 2. Tạo môi trường ảo (khuyến nghị)
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# 3. Cài thư viện
pip install -r requirements.txt
```

> **Lưu ý**: YOLOv8 sẽ tự tải file `.pt` khi chạy lần đầu (~6MB với model `n`).

---

## 🚀 Cách sử dụng

### 1. Tạo video demo để test (không cần webcam)
```bash
python demo_generate.py
# → Tạo file demo_traffic.mp4
```

### 2. Chạy bộ đếm xe
```bash
# Với file video
python counter.py --source demo_traffic.mp4

# Với webcam
python counter.py --source 0

# Dùng model lớn hơn (chính xác hơn, chậm hơn)
python counter.py --source video.mp4 --model s

# Điều chỉnh đường đếm (mặc định: 55% chiều cao)
python counter.py --source video.mp4 --line 0.45

# Lưu video kết quả
python counter.py --source video.mp4 --save

# Chỉ lưu, không hiển thị (server mode)
python counter.py --source video.mp4 --save --no-show
```

### 3. Phân tích nhiều video cùng lúc
```bash
python batch_analyze.py video1.mp4 video2.mp4 video3.mp4 --out report
# → Xuất report.csv và report.json
```

---

## ⚙️ Tham số

| Tham số | Mặc định | Mô tả |
|---|---|---|
| `--source` | `0` | Đường dẫn video hoặc `0` (webcam) |
| `--model` | `n` | Kích cỡ: `n` `s` `m` `l` `x` |
| `--line` | `0.55` | Vị trí đường đếm (0.0–1.0) |
| `--conf` | `0.35` | Ngưỡng confidence |
| `--save` | False | Lưu video output |
| `--no-show` | False | Không mở cửa sổ |

### So sánh model YOLOv8

| Model | Size | mAP | FPS (CPU) | FPS (GPU) |
|---|---|---|---|---|
| `n` (nano) | 6 MB | 37.3 | ~15 | ~100+ |
| `s` (small) | 22 MB | 44.9 | ~8 | ~80+ |
| `m` (medium) | 52 MB | 50.2 | ~4 | ~50+ |
| `l` (large) | 87 MB | 52.9 | ~2 | ~35+ |
| `x` (xlarge) | 136 MB | 53.9 | ~1 | ~25+ |

---

## 🏗️ Kiến trúc

```
Video Input
    │
    ▼
┌─────────────────────────┐
│  YOLOv8 Detection       │  ← Phát hiện xe trong frame
│  (COCO pretrained)      │
└──────────┬──────────────┘
           │  Bounding boxes + class IDs
           ▼
┌─────────────────────────┐
│  ByteTrack              │  ← Theo dõi, gán ID cho mỗi xe
│  (Multi-object tracker) │
└──────────┬──────────────┘
           │  Track IDs + trajectories
           ▼
┌─────────────────────────┐
│  VehicleCounter         │  ← Phát hiện xe vượt đường đếm
│  (Line crossing logic)  │
└──────────┬──────────────┘
           │  Counts per class + direction
           ▼
┌─────────────────────────┐
│  OpenCV Renderer        │  ← Vẽ UI, thống kê, xuất video
└─────────────────────────┘
```

---

## 📁 Cấu trúc project

```
traffic_counter/
├── counter.py          # Script chính — chạy đếm xe
├── batch_analyze.py    # Phân tích nhiều video + xuất báo cáo
├── demo_generate.py    # Tạo video test giả lập
├── requirements.txt    # Thư viện cần cài
└── README.md           # Tài liệu này
```

---

## 💡 Mẹo

- **Đường đếm**: Đặt ở giữa frame (`--line 0.5`) để tối ưu, tránh vùng giao nhau.
- **Confidence**: Tăng `--conf 0.5` nếu bị nhận diện nhầm, giảm `--conf 0.25` nếu bỏ sót xe.
- **CPU chậm**: Dùng `--model n` và giảm độ phân giải video trước.
- **GPU**: `ultralytics` tự dùng CUDA nếu có, không cần cấu hình thêm.# 🚗 AI Traffic Vehicle Counter

Hệ thống đếm xe giao thông tự động sử dụng **YOLOv8** (nhận diện) + **ByteTrack** (tracking) + **OpenCV** (xử lý video).

---

## 📋 Tính năng

| Tính năng | Mô tả |
|---|---|
| 🎯 Nhận diện | YOLOv8 pre-trained COCO — 5 loại xe |
| 🔄 Tracking | ByteTrack — giữ ID xe qua các frame |
| 📏 Đường đếm | Đường kẻ ảo, đếm 2 chiều ↑↓ |
| 📊 Thống kê | Real-time panel + xuất CSV/JSON |
| 🎬 Đầu vào | Video file, webcam, hoặc stream URL |
| 💾 Lưu kết quả | Video output + báo cáo |

### Loại xe được nhận diện
- 🚗 Ô tô (car)
- 🏍️ Xe máy (motorcycle)  
- 🚌 Xe buýt (bus)
- 🚚 Xe tải (truck)
- 🚲 Xe đạp (bicycle)

---

## 🛠️ Cài đặt

```bash
# 1. Clone / tải project
cd traffic_counter

# 2. Tạo môi trường ảo (khuyến nghị)
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# 3. Cài thư viện
pip install -r requirements.txt
```

> **Lưu ý**: YOLOv8 sẽ tự tải file `.pt` khi chạy lần đầu (~6MB với model `n`).

---

## 🚀 Cách sử dụng

### 1. Tạo video demo để test (không cần webcam)
```bash
python demo_generate.py
# → Tạo file demo_traffic.mp4
```

### 2. Chạy bộ đếm xe
```bash
# Với file video
python counter.py --source demo_traffic.mp4

# Với webcam
python counter.py --source 0

# Dùng model lớn hơn (chính xác hơn, chậm hơn)
python counter.py --source video.mp4 --model s

# Điều chỉnh đường đếm (mặc định: 55% chiều cao)
python counter.py --source video.mp4 --line 0.45

# Lưu video kết quả
python counter.py --source video.mp4 --save

# Chỉ lưu, không hiển thị (server mode)
python counter.py --source video.mp4 --save --no-show
```

### 3. Phân tích nhiều video cùng lúc
```bash
python batch_analyze.py video1.mp4 video2.mp4 video3.mp4 --out report
# → Xuất report.csv và report.json
```

---

## ⚙️ Tham số

| Tham số | Mặc định | Mô tả |
|---|---|---|
| `--source` | `0` | Đường dẫn video hoặc `0` (webcam) |
| `--model` | `n` | Kích cỡ: `n` `s` `m` `l` `x` |
| `--line` | `0.55` | Vị trí đường đếm (0.0–1.0) |
| `--conf` | `0.35` | Ngưỡng confidence |
| `--save` | False | Lưu video output |
| `--no-show` | False | Không mở cửa sổ |

### So sánh model YOLOv8

| Model | Size | mAP | FPS (CPU) | FPS (GPU) |
|---|---|---|---|---|
| `n` (nano) | 6 MB | 37.3 | ~15 | ~100+ |
| `s` (small) | 22 MB | 44.9 | ~8 | ~80+ |
| `m` (medium) | 52 MB | 50.2 | ~4 | ~50+ |
| `l` (large) | 87 MB | 52.9 | ~2 | ~35+ |
| `x` (xlarge) | 136 MB | 53.9 | ~1 | ~25+ |

---

## 🏗️ Kiến trúc

```
Video Input
    │
    ▼
┌─────────────────────────┐
│  YOLOv8 Detection       │  ← Phát hiện xe trong frame
│  (COCO pretrained)      │
└──────────┬──────────────┘
           │  Bounding boxes + class IDs
           ▼
┌─────────────────────────┐
│  ByteTrack              │  ← Theo dõi, gán ID cho mỗi xe
│  (Multi-object tracker) │
└──────────┬──────────────┘
           │  Track IDs + trajectories
           ▼
┌─────────────────────────┐
│  VehicleCounter         │  ← Phát hiện xe vượt đường đếm
│  (Line crossing logic)  │
└──────────┬──────────────┘
           │  Counts per class + direction
           ▼
┌─────────────────────────┐
│  OpenCV Renderer        │  ← Vẽ UI, thống kê, xuất video
└─────────────────────────┘
```

---

## 📁 Cấu trúc project

```
traffic_counter/
├── counter.py          # Script chính — chạy đếm xe
├── batch_analyze.py    # Phân tích nhiều video + xuất báo cáo
├── demo_generate.py    # Tạo video test giả lập
├── requirements.txt    # Thư viện cần cài
└── README.md           # Tài liệu này
```

---

## 💡 Mẹo

- **Đường đếm**: Đặt ở giữa frame (`--line 0.5`) để tối ưu, tránh vùng giao nhau.
- **Confidence**: Tăng `--conf 0.5` nếu bị nhận diện nhầm, giảm `--conf 0.25` nếu bỏ sót xe.
- **CPU chậm**: Dùng `--model n` và giảm độ phân giải video trước.
- **GPU**: `ultralytics` tự dùng CUDA nếu có, không cần cấu hình thêm.