# Báo cáo Day 25: SRE cho dịch vụ LLM

Họ tên: _(điền)_ · MSSV: _(điền)_ · Máy đo: Intel Core i7-1355U (10 nhân, 12 luồng), Windows 11 Home Single Language, Python 3.11.9 (AMD64)

Mọi số liệu dẫn kèm đường dẫn tệp trong `results/`.

## Phần A: SLI, SLO và baseline

**A1. Lựa chọn SLI và lý do tách TTFT/TPOT**

Hệ thống sử dụng hai nhóm SLI chính để đánh giá chất lượng dịch vụ. Đối với khả năng sẵn sàng (Availability), SLI được xác định bằng tỷ lệ request được xử lý thành công trên tổng số request gửi đến gateway (`success_rate`). Đối với độ trễ (Latency), hệ thống sử dụng phân vị thứ 95 của thời gian tạo token đầu tiên (TTFT p95), với mục tiêu 95% request có TTFT không vượt quá 800 ms.

TTFT và TPOT được theo dõi riêng biệt vì chúng phản ánh hai khía cạnh khác nhau của trải nghiệm người dùng khi tương tác với mô hình ngôn ngữ lớn. TTFT đo thời gian người dùng phải chờ trước khi nhận được token đầu tiên, trong khi TPOT phản ánh tốc độ sinh các token tiếp theo. Việc gộp hai chỉ số thành một giá trị latency duy nhất có thể che khuất nguyên nhân gây chậm trễ, chẳng hạn hệ thống có TTFT cao nhưng tốc độ sinh token sau đó vẫn ổn định. Vì vậy, việc theo dõi riêng TTFT và TPOT giúp đánh giá chính xác hơn trải nghiệm streaming và xác định các vấn đề hiệu năng của hệ thống.

Ngoài ra, chỉ số `good_rate` được sử dụng như một thước đo tổng hợp, phản ánh tỷ lệ request vừa thành công vừa đáp ứng ngưỡng TTFT của SLO.

**A2. Kiểm chứng p95 TTFT từ dữ liệu baseline**

Từ tệp `results/baseline.requests.jsonl`, tiến hành trích xuất trường `ttft_ms` của 137 request, loại bỏ các giá trị không hợp lệ và sắp xếp danh sách theo thứ tự tăng dần. Sau đó, tính phân vị thứ 95 theo phương pháp percentile được sử dụng trong harness của bài thực hành.

Kết quả tính toán thu được TTFT p95 = 203 ms, trùng khớp với giá trị được ghi nhận trong `results/baseline.json`. Điều này cho thấy kết quả tổng hợp của harness phản ánh đúng dữ liệu request đầu vào. Chênh lệch có thể xuất hiện nếu sử dụng phương pháp percentile khác, chẳng hạn nội suy tuyến tính thay vì phương pháp lấy phần tử tại vị trí chỉ số nguyên.

**A3. Tính toán Error Budget**

Với SLO Availability được thiết lập ở mức 99% trong cửa sổ 30 ngày, tỷ lệ lỗi cho phép (Error Budget) là 1%.

Tổng thời gian của cửa sổ đánh giá là: 30 × 24 × 60 = 43.200 phút.

Do đó, thời gian gián đoạn tương đương được phép là: 43.200 × 1% = 432 phút, tương đương 7 giờ 12 phút.

Với lưu lượng trung bình 300 request/phút, tổng số request trong 30 ngày là: 43.200 × 300 = 12.960.000 request.

Số request lỗi tối đa theo Error Budget là: 12.960.000 × 1% = 129.600 request.

Như vậy, hệ thống có ngân sách lỗi tương đương 432 phút gián đoạn hoặc 129.600 request lỗi trong cửa sổ 30 ngày, nếu xét theo tỷ lệ availability và giả định lưu lượng ổn định.

## Phần B: Resilience dưới chaos

**B1.** Bảng trước/sau theo từng hook:

| Thay đổi | errors: success / p95 / amp | outage: success / p95 / amp | ratelimit: success / p95 / amp |
|---|---|---|---|
| starter (`results/before/chaos.json`) | _(điền)_ | _(điền)_ | _(điền)_ |
| _(điền)_ | _(điền)_ | _(điền)_ | _(điền)_ |

**B2.** Status được retry và lý do: _(điền)_

**B3.** Đánh đổi `retry-after` với TTFT ở `ratelimit`: _(điền)_

## Phần C: Công bằng giữa tenant và load shedding

**C1.** Cách chọn `tenant_rate_per_s`, `tenant_burst`: _(điền)_

**C2.** 503 sớm so với xếp hàng, số `shop`/`noisy` trước và sau: _(điền)_

**C3.** Token bucket khi có nhiều replica và bản production: _(điền)_

## Phần D: Capacity, đầu gối, Little's law

**D1.** Đầu gối trước và sau, goodput theo offered: _(điền)_

**D2.** Kiểm Little's law: _(điền)_

**D3.** Số replica cho 60 req/s và giả định: _(điền)_

## Phần E: Cảnh báo, runbook, postmortem

**E1.** Ngưỡng và % budget mỗi rule: _(điền)_

**E2.** Runbook cảnh báo page nhanh: _(điền)_

**E3.** Postmortem sự cố `fast_burn` (≤ 1 trang): _(điền)_

## Ghi chú dùng AI

_(điền)_
