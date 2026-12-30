# Phân tích và thiết kế: sao kê BIDV

## 1. Input / Output

Quy ước: dữ liệu gõ vào là `str`. Mỗi giao dịch là tuple `(ngày, mã, số tiền, nội dung)`; số tiền âm là tiền ra. Lỗi dữ liệu được bắt trong `main` và in ra dạng `Lỗi: <thông báo>`, chương trình không dừng; lỗi thì không thêm giao dịch và không tăng số mã.

| Chức năng | Dữ liệu nhập (kiểu) | Kết quả in ra khi hợp lệ | Thông báo trong các bẫy |
|---|---|---|---|
| 1. Xem sao kê | không có | Từng dòng `2026-12-01 \| GD0001 \| 15.000.000đ \| Nhận lương`, ... theo ngày | Sổ rỗng: không in dòng nào |
| 2. Thêm giao dịch | ngày, số tiền, nội dung (đều str) | `Đã thêm GD0009 ở vị trí 6` (vị trí đếm từ 0) | Bẫy 4, thêm giao dịch ngày cũ: chèn đúng chỗ, **sau** các giao dịch cùng ngày (`2026-11-30` thì vào vị trí 0). Kiểm tra theo thứ tự ngày, số tiền, nội dung: `Lỗi: Ngày phải có dạng YYYY-MM-DD`; `Lỗi: Số tiền phải là số nguyên khác 0, từ -500000000 đến 500000000` (`0`, `1.5`, `abc`, `600000000`, rỗng, `--5`); `Lỗi: Nội dung phải có từ 1 đến 30 ký tự`. Dấu `+` đứng đầu số tiền được chấp nhận |
| 3. Tra theo khoảng ngày | từ ngày, đến ngày (str) | Các giao dịch trong khoảng, rồi `Có 4 giao dịch \| tiền vào 2.000.000đ \| tiền ra -254.000đ` | Bẫy 1: hai đầu đều được tính, nhiều giao dịch cùng ngày ở hai đầu đều đủ. Bẫy 2, khoảng không có giao dịch hoặc sổ rỗng: `Có 0 giao dịch \| tiền vào 0đ \| tiền ra 0đ`. Bẫy 3: khoảng ngược `Lỗi: Khoảng ngày không hợp lệ: 2026-12-08 - 2026-12-01`; ngày sai `Lỗi: Ngày phải có dạng YYYY-MM-DD`; không in giao dịch nào |
| 4. Đo so sánh | không có | Bảng `n \| duyệt cả sổ (ms) \| bisect (ms)` cho n = 20.000, 40.000, 80.000 | Dữ liệu và 200 khoảng ngày được dựng ngoài phần tính giờ, hai cách dùng chung dữ liệu |
| 5. Thoát | không có | `Sổ có 9 giao dịch. Tạm biệt!` | Menu nhập khác 1 đến 5: `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5.` |

Bẫy 5 (tài khoản doanh nghiệp): 20.000 lần tra trên 200.000 giao dịch xong trong 2 giây vì mỗi lần `bounds` chỉ gồm hai phép `bisect` (không `for`, không `while`).

## 2. Luồng chương trình

```plaintext
main():
    statement = Statement(make_rows())              # rows và dates luôn khớp nhau
    lặp mãi:
        in menu; đọc choice
        thử:
            "1": in từng giao dịch của statement.rows
            "2": đọc ngày, số tiền, nội dung; (mã, vị trí) = statement.add(...); in "Đã thêm <mã> ở vị trí <vị trí>"
            "3": đọc từ ngày, đến ngày; in từng giao dịch của statement.period(...);
                 (k, vào, ra) = statement.summary(...); in "Có <k> giao dịch | tiền vào <vào> | tiền ra <ra>"
            "4": in tiêu đề; với mỗi dòng của benchmark(): in "n | ms duyệt | ms bisect"
            "5": in "Sổ có <số giao dịch> giao dịch. Tạm biệt!", thoát vòng lặp
            khác: in "Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5."
        bắt ValueError: in "Lỗi: <thông báo>"        # chương trình không dừng
        bắt EOFError: thoát vòng lặp

bounds(start, end):
    start, end = check_date(...); nếu start > end: báo "Khoảng ngày không hợp lệ: <start> - <end>"
    trả (bisect_left(dates, start), bisect_right(dates, end))

period(start, end):   (i, j) = bounds(...); trả rows[i:j]                # lát cắt, list mới
summary(start, end):  duyệt period(...): cộng số tiền dương vào "tiền vào", số tiền âm vào "tiền ra"; trả (số giao dịch, vào, ra)
add(date, amount, note):
    kiểm tra ngày, số tiền, nội dung (lỗi thì dừng, chưa đổi gì)
    i = bisect_right(dates, date); code = "GD" + số mã (4 chữ số); tăng số mã
    rows.insert(i, giao dịch); dates.insert(i, date); trả (code, i)
```

Các hàm nghiệp vụ không gọi `input()`, `print()`.

## 3. Chọn bisect_left / bisect_right; bảng hai mốc

`dates` của sổ mẫu: `[12-01, 12-01, 12-03, 12-05, 12-05, 12-05, 12-08, 12-10]` (vị trí 0 đến 7, tiền tố `2026-` bỏ cho gọn).

- **Ngày đầu của khoảng: `bisect_left`.** Trả vị trí của giao dịch đầu tiên có ngày **lớn hơn hoặc bằng** ngày đầu, tức đứng **trước** các giao dịch cùng ngày đó, nên không bỏ sót giao dịch nào của ngày đầu.
- **Ngày cuối của khoảng: `bisect_right`.** Trả vị trí **ngay sau** giao dịch cuối cùng có ngày nhỏ hơn hoặc bằng ngày cuối, tức đứng **sau** các giao dịch cùng ngày đó, nên lát cắt `rows[trái:phải]` lấy đủ ngày cuối.
- **Vị trí thêm giao dịch: `bisect_right`.** Giao dịch mới cùng ngày phải đứng **sau** các giao dịch đã có của ngày đó (giữ thứ tự phát sinh), nên chèn vào chỗ sau cùng của nhóm cùng ngày.

Bảng hai mốc `(bisect_left(start), bisect_right(end))`, kèm kết quả nếu dùng nhầm hàm:

| Khoảng | Mốc đầu `bisect_left` | Mốc đầu nếu dùng nhầm `bisect_right` | Mốc cuối `bisect_right` | Mốc cuối nếu dùng nhầm `bisect_left` | Lát cắt đúng | Số giao dịch |
|---|---|---|---|---|---|---|
| 12-01 đến 12-05 (Bẫy 1) | 0 | 2 (mất 2 giao dịch ngày 01) | 6 | 3 (mất 3 giao dịch ngày 05) | `rows[0:6]` | 6 |
| 12-05 đến 12-05 | 3 | 6 (rỗng) | 6 | 3 (rỗng) | `rows[3:6]` | 3 |
| 12-06 đến 12-07 (Bẫy 2) | 6 | 6 | 6 | 6 | `rows[6:6]` | 0 |
| 11-01 đến 11-30 (Bẫy 2) | 0 | 0 | 0 | 0 | `rows[0:0]` | 0 |

Khoảng không có giao dịch có hai mốc bằng nhau nên lát cắt rỗng, và sổ rỗng cũng cho `rows[0:0]`.

## 4. List dates song song

**Vì sao cần list `dates` riêng.** `bisect` cần một list đã xếp gồm các phần tử so sánh được với giá trị cần tìm. `rows` là list các tuple `(ngày, mã, tiền, nội dung)`, nên so một chuỗi ngày với tuple sẽ báo lỗi kiểu dữ liệu; còn muốn tìm trực tiếp trên `rows` thì phải truyền thêm hàm lấy khóa (tham số `key` của `bisect`, có từ Python 3.10), khi đó mỗi bước nhị phân phải gọi thêm một hàm Python. `dates` là list chuỗi ngày thuần nên `bisect` so sánh trực tiếp bằng mã C, đơn giản và nhanh; `dates[i]` luôn là ngày của `rows[i]`, nên vị trí tìm được trên `dates` dùng ngay cho `rows`.

**Cái giá phải trả khi thêm giao dịch:**
- Phải **chèn vào cả hai list** ở cùng một vị trí; nếu quên một list thì `dates` và `rows` lệch nhau và mọi lần tra sau đều sai.
- `list.insert` dời mọi phần tử phía sau sang phải, nên thêm giao dịch là **O(n)** và phải làm hai lần (một cho mỗi list); tìm vị trí bằng `bisect_right` chỉ O(log n) nên phần dời phần tử mới là phần tốn nhất.
- Tốn thêm bộ nhớ cho một list n phần tử (tham chiếu đến các chuỗi ngày), và mọi thao tác khác làm đổi sổ (xóa, sửa ngày) cũng phải cập nhật cả hai list.

Đổi lại, tra khoảng ngày giảm từ O(n) xuống O(log n), phù hợp vì sao kê được tra nhiều hơn nhiều so với thêm giao dịch.

## 5. Số đo và Big-O

Phiên bản Python, máy đo: Python 3.12.3, Linux x86_64 (môi trường lúc soạn bài). **Hãy chạy `python main.py`, chọn chức năng 4 trên máy của bạn rồi thay bảng dưới bằng số đo của bạn và ghi lại phiên bản Python, máy đo.**

| n | duyệt cả sổ (ms) | bisect (ms) |
|---|---|---|
| 20000 | 152.6 | 0.49 |
| 40000 | 359.5 | 0.57 |
| 80000 | 775.7 | 0.65 |

200 khoảng ngày ngẫu nhiên (hạt giống 20), thời gian cho cả 200 lần tra.

**Big-O** (n là số giao dịch, k là số giao dịch trong khoảng tra):

| Hàm | Big-O | Lý do |
|---|---|---|
| `period_scan` | O(n) mỗi lần tra | Duyệt mọi giao dịch của sổ để kiểm tra ngày, dù khoảng chỉ có vài giao dịch |
| `bounds` | O(log n) | Hai lần `bisect` trên `dates`, mỗi lần loại một nửa; không phụ thuộc k |
| `period`, `summary` | O(log n + k) | `bounds` rồi chép (hoặc duyệt) đúng k giao dịch trong khoảng |
| `add` | O(n) | `bisect_right` O(log n) nhưng `insert` vào hai list phải dời các phần tử phía sau |

**Nhận xét khi n gấp đôi:** cột duyệt cả sổ tăng khoảng **2,2 đến 2,4 lần** (152,6 → 359,5 → 775,7), đúng với O(n): gấp đôi số giao dịch thì gấp đôi phần phải duyệt cho cùng số lần tra. Cột `bisect` gần như đứng yên (0,49 → 0,57 → 0,65 ms, chênh lệch cỡ nhiễu của phép đo), khớp với O(log n): gấp đôi n chỉ thêm khoảng một bước nhị phân. Ở n = 80.000 `bisect` nhanh hơn khoảng 1.200 lần. Lưu ý cột `bisect` chỉ đo `bounds` (tìm hai mốc), không gồm việc chép k giao dịch của khoảng.
